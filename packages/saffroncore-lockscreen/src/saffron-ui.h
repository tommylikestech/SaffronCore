/* SaffronCore Project, 2026. GPL-3.0-or-later. */
#ifndef SAFFRON_UI_H
#define SAFFRON_UI_H
#include "swaylock.h"
void saffron_ui_init(struct swaylock_state *state);
void saffron_ui_start(struct swaylock_state *state);
bool saffron_ui_render(struct swaylock_surface *surface);
#endif
