// Small policy helpers shared by the shell controls and their behavior tests.
export function barVisible({enabled, locked, overview, autoHide, desktop, revealed, focused}) {
    return enabled && !locked && !overview && (!autoHide || desktop || revealed || focused);
}

// A visible resting bar is an orb. Only interaction opens the full controls.
export function barPresentation({enabled, locked, overview, autoHide, desktop, revealed, focused, notification}) {
    if (!enabled || locked || overview || notification) return 'hidden';
    if (revealed || focused) return 'expanded';
    return !autoHide || desktop ? 'orb' : 'hidden';
}

export function movePinnedApp(ids, app, target, after = false) {
    if (app === target) return [...ids];
    const result = ids.filter(id => id !== app);
    const anchor = result.indexOf(target);
    result.splice(anchor < 0 ? result.length : anchor + Number(after), 0, app);
    return result;
}
