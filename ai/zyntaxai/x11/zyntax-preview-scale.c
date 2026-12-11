#define _POSIX_C_SOURCE 200809L
#include <dlfcn.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

typedef struct _GtkWindow GtkWindow;
typedef struct _GtkWidget GtkWidget;
typedef struct _GdkScreen GdkScreen;

extern const char *gtk_window_get_title(GtkWindow *);
extern int gtk_window_get_resizable(GtkWindow *);
extern int gtk_window_get_skip_taskbar_hint(GtkWindow *);
extern GdkScreen *gtk_widget_get_screen(GtkWidget *);
extern double gdk_screen_get_resolution(GdkScreen *);

/* Keep the shim in ZyntaxAI's main process when it starts WebKit or a browser. */
__attribute__((constructor)) static void keep_preload_local(void) {
    const char *shim = getenv("ZYNTAXAI_PREVIEW_PRELOAD");
    const char *preload = getenv("LD_PRELOAD");
    if (!shim || !preload) return;
    size_t length = strlen(shim);
    if (strncmp(preload, shim, length) == 0) {
        if (preload[length] == '\0') unsetenv("LD_PRELOAD");
        else if (preload[length] == ':') setenv("LD_PRELOAD", preload + length + 1, 1);
    }
    unsetenv("ZYNTAXAI_PREVIEW_PRELOAD");
}

void gtk_window_resize(GtkWindow *window, int width, int height) {
    static void (*resize)(GtkWindow *, int, int);
    if (!resize) resize = dlsym(RTLD_NEXT, "gtk_window_resize");

    /* ZyntaxAI measures the 560-wide overlay in CSS pixels. WebKitGTK applies
       the font DPI to those pixels, while GTK's resize uses logical pixels. */
    const char *title = gtk_window_get_title(window);
    if (width == 560 && height > 0 && title && strcmp(title, "ZyntaxAI") == 0 &&
        !gtk_window_get_resizable(window) && gtk_window_get_skip_taskbar_hint(window)) {
        GdkScreen *screen = gtk_widget_get_screen((GtkWidget *)window);
        double dpi = screen ? gdk_screen_get_resolution(screen) : 96.0;
        if (dpi > 96.0 && dpi <= 384.0) height = (int)ceil(height * dpi / 96.0);
    }
    resize(window, width, height);
}
