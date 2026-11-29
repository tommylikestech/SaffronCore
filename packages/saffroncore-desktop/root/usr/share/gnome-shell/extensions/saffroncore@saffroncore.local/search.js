// Plain JavaScript so search can be tested without a running shell.
export function normalize(text) {
    return String(text ?? '').normalize('NFKD').replace(/\p{M}/gu, '').toLocaleLowerCase();
}

export function rankMatches(items, query, limit = 7) {
    const needle = normalize(query).trim();
    if (!needle) return items.slice(0, limit);
    const words = needle.split(/\s+/);
    return items.map((item, index) => {
        const title = normalize(item.title);
        const text = `${title} ${normalize(item.detail)} ${normalize(item.keywords)}`;
        if (!words.every(word => text.includes(word))) return null;
        const score = title === needle ? 0 : title.startsWith(needle) ? 1 : title.includes(needle) ? 2 : 3;
        return {item, score, index};
    }).filter(Boolean).sort((a, b) => a.score - b.score || a.index - b.index)
        .slice(0, limit).map(match => match.item);
}
