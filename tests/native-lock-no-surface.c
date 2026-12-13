/* Disposable-VM protocol regression: locking must hide every desktop output,
 * even when the locker never submits a surface. Never installed in the OS. */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>
#include <wayland-client.h>
#include "ext-session-lock-v1-client-protocol.h"
static struct ext_session_lock_manager_v1 *manager;
static int acknowledged;
static void global(void *data, struct wl_registry *registry, uint32_t name,
                   const char *interface, uint32_t version) {
    if (!strcmp(interface,"ext_session_lock_manager_v1"))
        manager=wl_registry_bind(registry,name,&ext_session_lock_manager_v1_interface,1);
}
static void removed(void *data,struct wl_registry *registry,uint32_t name) {}
static const struct wl_registry_listener registry_listener={global,removed};
static void locked(void *data,struct ext_session_lock_v1 *lock) {
    acknowledged=1;
    puts("LOCKED acknowledged without a lock surface");fflush(stdout);
}
static void finished(void *data,struct ext_session_lock_v1 *lock) {
    fputs("Lock request rejected\n",stderr);exit(3);
}
static const struct ext_session_lock_v1_listener lock_listener={locked,finished};
int main(int argc,char **argv) {
    char vendor[64]={0};
    FILE *file=fopen("/sys/class/dmi/id/sys_vendor","r");
    if (!file || !fgets(vendor,sizeof(vendor),file) || strcmp(vendor,"QEMU\n"))
        return 2;
    fclose(file);
    struct wl_display *display=wl_display_connect(NULL);
    if (!display) return 2;
    struct wl_registry *registry=wl_display_get_registry(display);
    wl_registry_add_listener(registry,&registry_listener,NULL);
    wl_display_roundtrip(display);
    if (!manager) return 2;
    struct ext_session_lock_v1 *lock=ext_session_lock_manager_v1_lock(manager);
    ext_session_lock_v1_add_listener(lock,&lock_listener,NULL);
    wl_display_roundtrip(display);
    if (argc>1 && !strcmp(argv[1],"early")) {
        wl_display_disconnect(display);return 0;
    }
    alarm(15);
    while (!acknowledged && wl_display_dispatch(display)>=0) {}
    sleep(8);
    /* Crash/disconnect, never send unlock_and_destroy. */
    wl_display_disconnect(display);
    return acknowledged ? 0 : 1;
}
