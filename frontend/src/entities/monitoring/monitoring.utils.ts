
export function keyWithoutEnumeration(key:string) {
    if (!key.includes("_")) {
        return key;
    }

    let filtered = new Array<String>();
    key.split(".").forEach(e => filtered.push(e.split("_").shift().toString()));

    return filtered.join(".");
}

export function isParentKey(pattern:string, fullKey:string) {
    const parentParts = fullKey.split(".");
    parentParts.pop();

    return matchesMonitorKeyPattern(pattern, parentParts.join("."))
}

export function matchesMonitorKeyPattern(pattern:string, fullKey:string) {
    /*
        Syntax: COMP* -> take everything afterwards
        COMP_MULTI|*_EXTRA|* -> matches exact or take anything (fullKey must match the amount of args (underscores))
    */

    const patternArgs = pattern.split(".");
    const keyArgs = fullKey.split(".");

    //console.log(patternArgs, keyArgs);

    if (patternArgs.length !== keyArgs.length) {
        return false;
    }

    if (pattern === fullKey) {
        return true;
    }

    for (let i = 0; i < patternArgs.length; i++) {
        const pArgs = patternArgs[i].split("_");
        const kArgs = keyArgs[i].split("_");

        if (pArgs.length === 1) {
            // Just compare componentn type -> startswith
            if (pArgs[0].endsWith("*") && keyArgs[i].startsWith(pArgs[0].replaceAll("*", ""))) {
                continue;
            }

            // Must match exactly
            if (pArgs[0] === keyArgs[i]) {
                continue;
            }

            //console.log(pArgs[0], keyArgs[i], "no match (1)");
            return false;
        }

        // Multiple instance or extra identifier (must match both if no stars)
        if (pArgs.length === 2 && kArgs.length === 2) {
            // Needed?
        }

        // Multiple instance + extra identifier
        if (pArgs.length === 3 && kArgs.length === 3) {
            const multi = pArgs[1];
            const extra = pArgs[2];

            if (pArgs[0] === kArgs[0] && (multi === "*" || multi === kArgs[1]) && (extra === "*" || extra === kArgs[2])) {
                continue;
            }

            //console.log(pArgs, kArgs, "no match (3)");
            return false;
        }
    }
    
    return true;
}