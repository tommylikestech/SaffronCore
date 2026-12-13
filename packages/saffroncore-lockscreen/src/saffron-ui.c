/* Original SaffronCore presentation layer. GPL-3.0-or-later, 2026.
 * Authentication, password storage and the Wayland lock remain in swaylock.
 * This file reads only the password LENGTH, never its contents.
 */
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
#include <gdk-pixbuf/gdk-pixbuf.h>
#include <pango/pangocairo.h>
#include "saffron-ui.h"
#include "loop.h"
#include "cairo.h"

static char *greeting;
static cairo_surface_t *logo;
static int clock_size = 52, glass_opacity = 14;
static bool glass = true, show_date = true, show_greeting = true, twelve_hour;
static bool recovery;

static int number(const char *name, int fallback, int lower, int upper) {
 const char *value = getenv(name);
 if (!value || strlen(value) > 8) return fallback;
 char *end; errno = 0; long result = strtol(value, &end, 10);
 return errno || *end || result < lower || result > upper ? fallback : (int)result;
}

struct image_size { int width, height; };
static void image_prepared(GdkPixbufLoader *loader, int width, int height, gpointer data) {
 struct image_size *limit = data;
 double ratio = fmin(1.0, fmin((double)limit->width / fmax(width, 1),
                              (double)limit->height / fmax(height, 1)));
 gdk_pixbuf_loader_set_size(loader, fmax(1, width * ratio), fmax(1, height * ratio));
}

static cairo_surface_t *load_image(const char *path, int width, int height, bool trusted) {
 if (!path || strnlen(path, 4097) > 4096) return NULL;
 int fd = open(path, O_RDONLY | O_CLOEXEC | O_NONBLOCK | O_NOFOLLOW);
 if (fd < 0) return NULL;
 struct stat st;
 if (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_size < 8 || st.st_size > 16 * 1024 * 1024) {
  close(fd); return NULL;
 }
 size_t length = st.st_size, offset = 0;
 unsigned char *data = g_try_malloc(length);
 if (!data) { close(fd); return NULL; }
 while (offset < length) {
  ssize_t count = read(fd, data + offset, length - offset);
  if (count < 0 && errno == EINTR) continue;
  if (count <= 0) break;
  offset += count;
 }
 close(fd);
 if (offset != length) { g_free(data); return NULL; }
 bool raster = !memcmp(data, "\x89PNG\r\n\x1a\n", 8) || (data[0] == 0xff && data[1] == 0xd8);
 if (!trusted && !raster) { g_free(data); return NULL; }
 GdkPixbufLoader *loader = gdk_pixbuf_loader_new();
 struct image_size limit = {width, height};
 g_signal_connect(loader, "size-prepared", G_CALLBACK(image_prepared), &limit);
 GError *error = NULL;
 bool ok = gdk_pixbuf_loader_write(loader, data, length, &error);
 g_clear_error(&error);
 ok = gdk_pixbuf_loader_close(loader, &error) && ok;
 g_clear_error(&error); g_free(data);
 GdkPixbuf *image = ok ? gdk_pixbuf_loader_get_pixbuf(loader) : NULL;
 cairo_surface_t *result = NULL;
 if (image) {
  GdkPixbuf *oriented = gdk_pixbuf_apply_embedded_orientation(image);
  if (oriented) { result = gdk_cairo_image_surface_create_from_pixbuf(oriented); g_object_unref(oriented); }
 }
 g_object_unref(loader);
 if (result && cairo_surface_status(result) != CAIRO_STATUS_SUCCESS) {
  cairo_surface_destroy(result); result = NULL;
 }
 return result;
}

void saffron_ui_init(struct swaylock_state *state) {
 recovery = number("SAFFRONCORE_LOCK_RECOVERY", 0, 0, 1);
 if (recovery) return;  // Original Cairo indicator; no image decoding or Pango.
 clock_size = number("SAFFRONCORE_LOCK_CLOCK_SIZE", 52, 40, 64);
 glass_opacity = number("SAFFRONCORE_LOCK_OPACITY", 14, 0, 60);
 glass = number("SAFFRONCORE_LOCK_GLASS", 1, 0, 1);
 show_date = number("SAFFRONCORE_LOCK_DATE", 1, 0, 1);
 show_greeting = number("SAFFRONCORE_LOCK_GREETING", 1, 0, 1);
 twelve_hour = number("SAFFRONCORE_LOCK_12H", 0, 0, 1);
 const char *name = g_get_real_name();
 if (!name || !strcmp(name, "Unknown") || !*name) name = g_get_user_name();
 char *valid = g_utf8_make_valid(name ? name : "", -1);
 GString *clean = g_string_new(NULL);
 for (const char *p = valid; *p && clean->len < 192; p = g_utf8_next_char(p)) {
  gunichar c = g_utf8_get_char(p);
  if (!g_unichar_iscntrl(c) && g_unichar_type(c) != G_UNICODE_FORMAT) g_string_append_unichar(clean, c);
 }
 greeting = *clean->str ? g_strdup_printf("Hello, %s", clean->str) : g_strdup("Welcome back");
 g_string_free(clean, TRUE); g_free(valid);
 logo = load_image("/usr/share/icons/hicolor/scalable/apps/saffroncore.svg", 64, 64, true);
 if (wl_list_empty(&state->images)) {
  cairo_surface_t *image = load_image(getenv("SAFFRONCORE_LOCK_BACKGROUND"), 2560, 1440, false);
  if (!image) image = load_image("/usr/share/backgrounds/saffroncore/orbit.svg", 2560, 1440, true);
  if (image) {
   struct swaylock_image *background = calloc(1, sizeof(*background));
   if (background) {
    background->cairo_surface = image;
    wl_list_insert(&state->images, &background->link);
   } else cairo_surface_destroy(image);
  }
 }
}

static void refresh_clock(void *data) {
 struct swaylock_state *state = data;
 damage_state(state);
 time_t now = time(NULL);
 loop_add_timer(state->eventloop, (60 - (now % 60)) * 1000, refresh_clock, state);
}

void saffron_ui_start(struct swaylock_state *state) {
 if (recovery) return;
 time_t now = time(NULL);
 loop_add_timer(state->eventloop, (60 - (now % 60)) * 1000, refresh_clock, state);
}

static void rounded(cairo_t *cr, double x, double y, double w, double h, double radius) {
 const double pi = 3.141592653589793;
 cairo_new_sub_path(cr);
 cairo_arc(cr, x+w-radius, y+radius, radius, -pi/2, 0);
 cairo_arc(cr, x+w-radius, y+h-radius, radius, 0, pi/2);
 cairo_arc(cr, x+radius, y+h-radius, radius, pi/2, pi);
 cairo_arc(cr, x+radius, y+radius, radius, pi, 3*pi/2);
 cairo_close_path(cr);
}

static void text(cairo_t *cr, const char *value, double x, double y, double width,
                 double size, PangoWeight weight, double red, double green, double blue, double alpha) {
 PangoLayout *layout = pango_cairo_create_layout(cr);
 PangoFontDescription *font = pango_font_description_new();
 pango_font_description_set_family(font, "Inter");
 pango_font_description_set_absolute_size(font, size * PANGO_SCALE);
 pango_font_description_set_weight(font, weight);
 pango_layout_set_font_description(layout, font);
 pango_layout_set_width(layout, width * PANGO_SCALE);
 pango_layout_set_ellipsize(layout, PANGO_ELLIPSIZE_END);
 pango_layout_set_single_paragraph_mode(layout, TRUE);
 pango_layout_set_alignment(layout, PANGO_ALIGN_CENTER);
 pango_layout_set_text(layout, value, -1);
 cairo_move_to(cr, x, y); cairo_set_source_rgba(cr, red, green, blue, alpha);
 pango_cairo_show_layout(cr, layout);
 pango_font_description_free(font); g_object_unref(layout);
}

bool saffron_ui_render(struct swaylock_surface *surface) {
 if (recovery) return false;
 struct swaylock_state *state = surface->state;
 const int design_width = 460, design_height = 530;
 double fit = fmin(1.0, fmin((double)surface->width/design_width, (double)surface->height/design_height));
 int width = fmax(1, (int)ceil(design_width*fit)), height = fmax(1, (int)ceil(design_height*fit));
 int scale = surface->scale;
 if (scale < 1 || scale > 8) return false;
 struct pool_buffer *buffer = get_next_buffer(state->shm, surface->indicator_buffers, width*scale, height*scale);
 if (!buffer) return false;
 cairo_t *cr = buffer->cairo;
 cairo_identity_matrix(cr);
 cairo_set_operator(cr, CAIRO_OPERATOR_SOURCE); cairo_set_source_rgba(cr,0,0,0,0); cairo_paint(cr);
 cairo_set_operator(cr, CAIRO_OPERATOR_OVER); cairo_scale(cr, scale*fit, scale*fit);
 cairo_set_antialias(cr, CAIRO_ANTIALIAS_BEST);
 if (logo) {
  cairo_save(cr); cairo_translate(cr, 202, 20);
  cairo_scale(cr, 56.0/cairo_image_surface_get_width(logo), 56.0/cairo_image_surface_get_height(logo));
  cairo_set_source_surface(cr, logo, 0, 0); cairo_paint(cr); cairo_restore(cr);
 }
 text(cr,"SaffronCore",30,88,400,14,PANGO_WEIGHT_MEDIUM,.93,.92,.96,.8);
 if (glass && glass_opacity) {
  rounded(cr,47,132,366,146,28);
  cairo_pattern_t *tint = cairo_pattern_create_linear(0,132,0,278);
  cairo_pattern_add_color_stop_rgba(tint,0,.91,.92,1,glass_opacity/100.0);
  cairo_pattern_add_color_stop_rgba(tint,1,.65,.70,.85,glass_opacity/180.0);
  cairo_set_source(cr,tint); cairo_fill_preserve(cr); cairo_pattern_destroy(tint);
  cairo_set_source_rgba(cr,1,1,1,.16); cairo_set_line_width(cr,1); cairo_stroke(cr);
 }
 time_t now = time(NULL); struct tm local;
 char clock[64]="", date[128]="", period[32]="";
 if (localtime_r(&now,&local)) {
  strftime(clock,sizeof(clock),twelve_hour ? "%I:%M" : "%H:%M",&local);
  if (twelve_hour && clock[0]=='0') memmove(clock,clock+1,strlen(clock));
  strftime(date,sizeof(date),"%A, %B %e",&local);
  if (twelve_hour) strftime(period,sizeof(period),"%p",&local);
 }
 text(cr,clock,35,142,390,clock_size*1.30,PANGO_WEIGHT_LIGHT,.97,.97,1,1);
 if (show_date || twelve_hour) {
  char *subtitle = show_date && twelve_hour ? g_strdup_printf("%s · %s",date,period)
                  : g_strdup(show_date ? date : period);
  text(cr,subtitle,40,241,380,14,PANGO_WEIGHT_NORMAL,.88,.89,.94,.92);
  g_free(subtitle);
 }
 if (show_greeting) text(cr,greeting,30,312,400,24,PANGO_WEIGHT_MEDIUM,1,.95,.9,1);
 const char *caption = show_greeting ? "Your space is ready." : "Unlock your desktop";
 text(cr,caption,30,350,400,14,PANGO_WEIGHT_NORMAL,.88,.89,.94,.85);
 bool invalid = state->auth_state == AUTH_STATE_INVALID;
 rounded(cr,64,395,332,50,16);
 cairo_set_source_rgba(cr,.08,.10,.16,.84); cairo_fill_preserve(cr);
 cairo_set_line_width(cr,1.2);
 cairo_set_source_rgba(cr,invalid ? 1 : .93, invalid ? .45 : .72, invalid ? .43 : .54,.8); cairo_stroke(cr);
 const char *field = "Password";
 char dots[37] = {0};
 if (state->password.len) {
  size_t count = state->password.display_length > 12 ? 12 : state->password.display_length;
  for (size_t i=0;i<count;i++) memcpy(dots+i*3,"\xe2\x80\xa2",3);
  field = dots;
 }
 text(cr,field,82,408,296,16,PANGO_WEIGHT_NORMAL,.96,.95,.98,.96);
 const char *status = "Type your password, then press Enter";
 if (state->auth_state == AUTH_STATE_VALIDATING) status = "Checking your password…";
 else if (invalid) status = "That password didn't work. Try again.";
 else if (state->xkb.caps_lock) status = "Caps Lock is on";
 else if (state->input_state == INPUT_STATE_CLEAR) status = "Password cleared";
 text(cr,status,20,465,420,13,PANGO_WEIGHT_NORMAL,1,invalid ? .58 : .88,invalid ? .55 : .80,.95);
 if (state->xkb.keymap && state->xkb.state) {
  xkb_layout_index_t total = xkb_keymap_num_layouts(state->xkb.keymap);
  for (xkb_layout_index_t i=0;i<total;i++) if (xkb_state_layout_index_is_active(state->xkb.state,i,XKB_STATE_LAYOUT_EFFECTIVE)) {
   const char *layout = xkb_keymap_layout_get_name(state->xkb.keymap,i);
   if (layout) text(cr,layout,40,499,380,11,PANGO_WEIGHT_NORMAL,.85,.87,.94,.7);
   break;
  }
 }
 wl_subsurface_set_position(surface->subsurface,(surface->width-width)/2,(surface->height-height)/2);
 wl_surface_set_buffer_scale(surface->child,scale);
 wl_surface_attach(surface->child,buffer->buffer,0,0);
 wl_surface_damage_buffer(surface->child,0,0,INT32_MAX,INT32_MAX);
 wl_surface_commit(surface->child);
 return true;
}
