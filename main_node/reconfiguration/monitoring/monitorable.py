import json
import time
import logging
import inspect
import linecache
from abc import ABCMeta
from contextlib import contextmanager

from tools.rabbitmq_common_tools import publish

class Monitorable:
    """Monitors all changes in the object"""

    experiment_id = None
    active = False

    logger = logging.getLogger("monitor_logger")

    # Set to false to ignore any registration until set to true again.
    # Monitoring functionallity for created instances will also be deactivated
    # Only use during startup otherwise race conditions might happen
    allow_registration = True 

    instances = [] # Temporarly save instances until there are processed

    def __init__(self, no_monitoring=False):
        if not Monitorable.allow_registration or no_monitoring:
            self.logger.debug("Inactive instance created: %s ID: %s no_monitoring: %s", self.__class__.__name__, id(self), no_monitoring)
            self.active = False
            return

        self.active = True
        self._created = int(time.time() * 1000)
        self._runtimes = {} # Keeps track of current runtime measurements

        self._attribute_data = {} # Adds additional attribute data. Keys: value_type, unit

        # Whitelist and blacklist for attribute tracking
        self._whitelist = None
        self._blacklist = ["_blacklist", "_runtimes", "_whitelist", "_attribute_data", "_created", "instances", "experiment_id", "active", "allow_registration"]

        Monitorable.instances.append(self)
        self.logger.debug("New instance created: %s ID: %s", self.__class__.__name__, id(self))

    def __setattr__(self, name, value):
        """Added default behavior to notify on value change. Does not affect lists, dicts, etc."""
        if not self.active or not Monitorable.allow_registration:
            super().__setattr__(name, value)
            return

        # New attribute registered
        if name not in self.__dict__:
            self._check_annotation(name, inspect.stack()[1])
            
        try:
            if (hasattr(self, name) and getattr(self, name) != value):
                self.attribute_value_changed(name, value, old_value=getattr(self, name))
        except Exception as e:
            print("WARNING: Exception in monitorable:", e)

        super().__setattr__(name, value)

    def _check_annotation(self, name, frame:inspect.FrameInfo):
        """Check for attribute comment annotations"""
        # Syntax:
        # @MWL [key value]*: (Monitor Whitelist) -> Adds attribute to whitelist (uses key and values to set attribute data)
        # @MAD [key value]*: (Monitor Attribute Data) -> Sets the attribute data uses key and values provided
        # @MBL -> Blacklists attribute

        # Cache whitelist and blacklist for all monitorable classes and use them instead of reparsing the annotations ??

        #print("Checking annotation for " + name)

        same_line:str = "".join(frame.code_context)
        if "#@M" in same_line:
            self._parse_annotation(name, "#@M" + same_line.split("#@M")[1])
            return

        above_line = linecache.getline(frame.filename, frame.lineno - 1).strip()
        if above_line.startswith("#@M"):
            self._parse_annotation(name, above_line)

    def _parse_annotation(self, attr:str, annotation:str):
        """Parse the annotation and perform specified action"""
        annotation = annotation.strip().replace("#", "").replace("\n", "").replace(",", "")
        args = annotation.split(" ")
        command = args[0]
        args = args[1:] #if len(args) > 1 else []

        #print("Parsing ", annotation, command, args)

        if command == "@MWL": # Whitelist add
            data = self._get_key_value_pairs(args)
            if data is not None:
                data["name"] =  attr
                self.whitelist_attributes([data])
            return
        elif command == "@MBL": # Blacklist
            self.blacklist_attributes([attr])
            return
        elif command == "@MAD":
            data = self._get_key_value_pairs(args)
            if data is not None:
                self.set_attribute_entry(attr, data.get("value_type"), data.get("unit"), whitelist=False)
            return

        self.logger.warning("Unable to process annotation: %s. No valid command found!", annotation)

    def _get_key_value_pairs(self, args:list[str]):
        """Parse key values from arg list"""
        if len(args) % 2 != 0:
            self.logger.warning("Unable to parse key value pairs: %s", args)
            return None

        data = {}
        for i in range(0, len(args), 2):
            data[args[i] if args[i] != "type" else "value_type"] = args[i + 1] # Convert "type" to "value_type" as a shortcut

        return data

    def attribute_value_changed(self, name, value, old_value=None):
        """Send a attribute change event. Old value may be None"""
        if not Monitorable.active or not self.active:
            return

        # Check whitelist
        if self._whitelist is not None and name not in self._whitelist:
            return

        # Check blacklist
        if name in self._blacklist:
            return

        event = {"type": "attribute_change",
                 "name": name,
                 "value": value,
                 "old_value": old_value}
                 #"value_type": self._attribute_types[name] if name in self._attribute_types else None}
        self.publish_event(event)

    def monitor_runtime(name:str|None=None):
        """Decorator to register a function for runtime monitoring"""
        def monitor_runtime(func):
            def inner(self:Monitorable, *args, **kwargs):
                if not Monitorable.active or not self.active:
                    return func(self, *args, **kwargs)
                
                start = time.time()
                ret_val = func(self, *args, **kwargs)
                duration = time.time() - start
                
                event = {
                    "type": "runtime",
                    "time_ms": duration * 1000,
                    "name": name if name is not None else func.__name__
                }
        
                self.publish_event(event)
                return ret_val
            return inner
        return monitor_runtime

    def start_runtime(self, name:str):
        """Start the a runtime measurement"""
        if not self.active:
            return
        
        self._runtimes[name] = time.time()

    def stop_runtime(self, name:str):
        """End and send runtime measurement"""
        if not self.active:
            return
        
        if name not in self._runtimes:
            raise Exception("Runtime measurement %s was never started", name)

        duration = (time.time() - self._runtimes[name])
        event = {
            "type": "runtime",
            "time_ms": duration * 1000,
            "name": name
        }

        del self._runtimes[name]
        self.publish_event(event)

    def get_attributes(self):
        """Return a dict with all class attributes for monitoring"""
        attributes = {}

        if not self.active:
            return attributes
        
        # Find valid attributes to monitor
        for attr, v in self.__dict__.items():
            if attr in self._blacklist or callable(v):
                continue

            # Whitelist
            if self._whitelist is not None and attr not in self._whitelist:
                continue

            attributes[attr] = v

        return attributes

    def whitelist_attributes(self, whitelist:list|None, overwrite:bool=False):
        """Add or overwrite the whitelistet attributes. Set `whitelist` to None to deactivate the whitelist.
        To define the default value type use a dict `{name: ATTR_NAME, value_type: TYPE, unit: UNIT}` or tuple with (NAME, VALUE_TYPE)"""
        if not self.active:
            return self
        
        # Deactivate whitelist
        if whitelist is None:
            self._whitelist = None
            return self

        # Overwrite/activate whitelist
        if self._whitelist is None or overwrite:
            self._whitelist = []

        # No special arguments
        if all([isinstance(e, str) for e in whitelist]):
            self._whitelist.extend(whitelist)
            return self

        # Parse additional arguments
        for e in whitelist:
            if isinstance(e, dict):
                if not "name" in e:
                    raise Exception("Missing required key 'name' for whitelisting attribute! ", e)

                n = e["name"]

                # Set attribute data and add to whitelist
                self.set_attribute_entry(n, value_type=e.get("value_type"), unit=e.get("unit"))
                continue
            elif isinstance(e, tuple):
                self.set_attribute_entry(e[0], value_type=e[1])
                continue

            self._whitelist.append(e)

        return self

    def set_attribute_entry(self, name:str, value_type:str|None=None, unit:str|None=None, whitelist:bool=True):
        """Add attribute data filles with default values"""
        if not self.active:
            return self
        
        self._attribute_data[name] = {
            "value_type": value_type,
            "unit": unit
        }

        # Also add to whitelist if present
        if whitelist and self._whitelist is None:
            self._whitelist = []

        if whitelist and name not in self._whitelist:
            self._whitelist.append(name)

    def blacklist_attributes(self, blacklist:list):
        """Add attributes to the blacklist so they will no longer be monitored"""
        if not self.active:
            return self
        
        self._blacklist.extend(blacklist)

        # Remove from whitelist if present
        if self._whitelist is None:
            return

        for e in blacklist:
            if e in self._whitelist:
                self._whitelist.remove(e)

    def get_attribute_data(self, attr_name:str):
        """Return the attribute data entry if present otherwise return the default values"""
        if attr_name not in self._attribute_data:
            return {"value_type": None,
                    "unit": None}
        
        return self._attribute_data[attr_name]

    def publish_event(self, event:dict):
        """Publish a monitor event. (Overwrite for unit tests)"""
        if not Monitorable.active or not self.active:
            return
        
        if Monitorable.experiment_id is None:
            raise Exception("experiment_id of this class must be set")

        event.update({
            "obj_id": id(self),
            #"class_name": str(type(self).__name__),
            #"module": str(self.__class__.__module__)
        })
        
        #print("Monitor Event published:", event)
        self.logger.debug("Monitor published event: %s %s %s", str(self), event, id(self))
        publish("reconf_monitor_event_exchange", Monitorable.experiment_id, json.dumps(event))

    @classmethod
    @contextmanager
    def no_registration(cls):
        Monitorable.allow_registration = False
        try:
            yield
        finally:
            Monitorable.allow_registration = True

class MonitorableABC(Monitorable, metaclass=ABCMeta):
    __slots__ = ()

    def __init__(self, no_monitoring=False):
        super().__init__(no_monitoring=no_monitoring)