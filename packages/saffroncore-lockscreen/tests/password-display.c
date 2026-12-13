/* Original SaffronCore regression test, GPL-3.0-or-later, 2026.
 * Includes the actual patched upstream input code; no PAM simulation.
 * Synthetic test strings only. This binary is not installed.
 */
#include <stdio.h>
#include "password.c"

int main(void) {
    char storage[32] = {0};
    struct swaylock_password pw = {
        .len = 0, .display_length = 0,
        .buffer_len = sizeof(storage), .buffer = storage,
    };
    assert(!backspace(&pw));
    const uint32_t input[] = {'B', 0x00f1, 0x00f6, '7', '?'};
    for (size_t i = 0; i < sizeof(input) / sizeof(input[0]); ++i) {
        append_ch(&pw, input[i]);
        assert(pw.display_length == i + 1);
    }
    assert(pw.len == 7);
    assert(strcmp(storage, "B\xc3\xb1\xc3\xb6" "7?") == 0);
    assert(backspace(&pw) && pw.len == 6 && pw.display_length == 4);
    assert(backspace(&pw) && pw.len == 5 && pw.display_length == 3);
    assert(backspace(&pw) && pw.len == 3 && pw.display_length == 2);
    assert(backspace(&pw) && pw.len == 1 && pw.display_length == 1);
    assert(backspace(&pw) && pw.len == 0 && pw.display_length == 0);
    assert(!backspace(&pw) && pw.display_length == 0);
    append_ch(&pw, 0x20ac);
    append_ch(&pw, 0x1f642);
    assert(pw.len == 7 && pw.display_length == 2);
    clear_password_buffer(&pw);
    assert(pw.len == 0 && pw.display_length == 0);
    for (size_t i = 0; i < sizeof(storage); ++i) assert(storage[i] == 0);
    /* Refused input must not add a dot; retain upstream capacity semantics. */
    pw.buffer_len = 5;
    append_ch(&pw, 0x20ac);
    assert(pw.len == 3 && pw.display_length == 1);
    append_ch(&pw, 'x');
    assert(pw.len == 3 && pw.display_length == 1);
    assert(backspace(&pw));
    append_ch(&pw, 'x');
    assert(pw.len == 1 && pw.display_length == 1);
    clear_password_buffer(&pw);
    assert(pw.len == 0 && pw.display_length == 0);
    puts("PASS: actual input preserves bytes, Unicode count, deletion, capacity and clearing");
    return 0;
}
