// Small policy helpers shared by the shell controls and their behavior tests.
export function barVisible({enabled, locked, overview, autoHide, desktop, revealed, focused}) {
    return enabled && !locked && !overview && (!autoHide || desktop || revealed || focused);
}

export function movePinnedApp(ids, app, target, after = false) {
    if (app === target) return [...ids];
    const result = ids.filter(id => id !== app);
    const anchor = result.indexOf(target);
    result.splice(anchor < 0 ? result.length : anchor + Number(after), 0, app);
    return result;
}
