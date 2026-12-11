#include <X11/Xatom.h>
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/extensions/Xrandr.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    int left, top, right, bottom;
} Bounds;

static Display *display;
static Window root;
static Atom clients, current_desktop, workarea, wm_state, skip_taskbar, move_request, supported;
static int randr_event;

static unsigned long *property(Window window, Atom atom, Atom type, long limit,
                               unsigned long *count) {
    Atom actual;
    int format;
    unsigned long remaining;
    unsigned char *data = NULL;
    *count = 0;
    if (XGetWindowProperty(display, window, atom, 0, limit, False, type, &actual,
                           &format, count, &remaining, &data) == Success &&
        actual == type && format == 32)
        return (unsigned long *)data;
    if (data) XFree(data);
    *count = 0;
    return NULL;
}

static int has_atom(Window window, Atom property_name, Atom needle) {
    unsigned long count;
    unsigned long *values = property(window, property_name, XA_ATOM, 4096, &count);
    int found = 0;
    for (unsigned long i = 0; i < count; i++) found |= values[i] == needle;
    if (values) XFree(values);
    return found;
}

static int is_overlay(Window window) {
    XClassHint hint;
    if (!XGetClassHint(display, window, &hint)) return 0;
    int matches = strcmp(hint.res_name, "zyntax") == 0 &&
                  strcmp(hint.res_class, "Zyntax") == 0;
    XFree(hint.res_name);
    XFree(hint.res_class);
    return matches && has_atom(window, wm_state, skip_taskbar);
}

static int max(int a, int b) { return a > b ? a : b; }
static int min(int a, int b) { return a < b ? a : b; }

static Bounds monitor_bounds(int x, int y, int width, int height) {
    XWindowAttributes screen;
    XGetWindowAttributes(display, root, &screen);
    Bounds bounds = {0, 0, screen.width, screen.height};
    if (!randr_event) return bounds;

    int count;
    XRRMonitorInfo *monitors = XRRGetMonitors(display, root, True, &count);
    long best = -1;
    for (int i = 0; monitors && i < count; i++) {
        XRRMonitorInfo *m = &monitors[i];
        int right = m->x + m->width, bottom = m->y + m->height;
        long overlap = (long)max(0, min(x + width, right) - max(x, m->x)) *
                       max(0, min(y + height, bottom) - max(y, m->y));
        if (overlap > best || (overlap == best && m->primary)) {
            bounds = (Bounds){m->x, m->y, right, bottom};
            best = overlap;
        }
    }
    if (monitors) XRRFreeMonitors(monitors);
    return bounds;
}

static Bounds usable_bounds(Bounds monitor) {
    unsigned long count;
    unsigned long *desktop = property(root, current_desktop, XA_CARDINAL, 1, &count);
    unsigned long index = count ? desktop[0] : 0;
    if (desktop) XFree(desktop);
    unsigned long *areas = property(root, workarea, XA_CARDINAL, 4096, &count);
    if (index < count / 4) {
        const unsigned long *a = areas + 4 * index;
        Bounds usable = {
            max(monitor.left, (int)a[0]), max(monitor.top, (int)a[1]),
            min(monitor.right, (int)a[0] + (int)a[2]),
            min(monitor.bottom, (int)a[1] + (int)a[3])
        };
        if (usable.right > usable.left && usable.bottom > usable.top) monitor = usable;
    }
    if (areas) XFree(areas);
    return monitor;
}

static void clamp_overlay(Window window) {
    XWindowAttributes a;
    Window child;
    int x, y;
    if (!XGetWindowAttributes(display, window, &a) ||
        a.map_state != IsViewable ||
        !XTranslateCoordinates(display, window, root, 0, 0, &x, &y, &child)) return;

    const int margin = 8;
    Bounds b = usable_bounds(monitor_bounds(x, y, a.width, a.height));
    int left = b.left + margin, top = b.top + margin;
    int limit_x = max(left, b.right - a.width - margin);
    int limit_y = max(top, b.bottom - a.height - margin);
    int next_x = min(max(x, left), limit_x);
    int next_y = min(max(y, top), limit_y);
    if (x == next_x && y == next_y) return;

    if (!a.override_redirect && has_atom(root, supported, move_request)) {
        XEvent event = {0};
        event.xclient.type = ClientMessage;
        event.xclient.window = window;
        event.xclient.message_type = move_request;
        event.xclient.format = 32;
        event.xclient.data.l[0] = StaticGravity | (1 << 8) | (1 << 9) | (1 << 12);
        event.xclient.data.l[1] = next_x;
        event.xclient.data.l[2] = next_y;
        XSendEvent(display, root, False, SubstructureRedirectMask | SubstructureNotifyMask, &event);
    } else {
        XMoveWindow(display, window, a.x + next_x - x, a.y + next_y - y);
    }
    XFlush(display);
}

static void track_overlay(Window window) {
    if (!is_overlay(window)) return;
    XSelectInput(display, window, StructureNotifyMask);
    clamp_overlay(window);
}

static void find_overlays(void) {
    unsigned long count;
    unsigned long *windows = property(root, clients, XA_WINDOW, 4096, &count);
    for (unsigned long i = 0; i < count; i++) track_overlay(windows[i]);
    if (windows) XFree(windows);
    if (count) return;

    Window parent, ignored_root, *children;
    unsigned int size;
    if (XQueryTree(display, root, &ignored_root, &parent, &children, &size)) {
        for (unsigned int i = 0; i < size; i++) track_overlay(children[i]);
        if (children) XFree(children);
    }
}

static int handle_error(Display *connection, XErrorEvent *error) {
    if (error->error_code != BadWindow) {
        char message[256];
        XGetErrorText(connection, error->error_code, message, sizeof message);
        fprintf(stderr, "ZyntaxAI preview: %s\n", message);
    }
    return 0;
}

int main(void) {
    display = XOpenDisplay(NULL);
    if (!display) {
        fputs("ZyntaxAI preview: could not open the X11 display\n", stderr);
        return 1;
    }
    XSetErrorHandler(handle_error);
    root = DefaultRootWindow(display);
    clients = XInternAtom(display, "_NET_CLIENT_LIST", False);
    current_desktop = XInternAtom(display, "_NET_CURRENT_DESKTOP", False);
    workarea = XInternAtom(display, "_NET_WORKAREA", False);
    wm_state = XInternAtom(display, "_NET_WM_STATE", False);
    skip_taskbar = XInternAtom(display, "_NET_WM_STATE_SKIP_TASKBAR", False);
    move_request = XInternAtom(display, "_NET_MOVERESIZE_WINDOW", False);
    supported = XInternAtom(display, "_NET_SUPPORTED", False);
    int randr_error, major, minor;
    if (!XRRQueryExtension(display, &randr_event, &randr_error) ||
        !XRRQueryVersion(display, &major, &minor) || major < 1 || (major == 1 && minor < 5))
        randr_event = 0;
    if (randr_event) XRRSelectInput(display, root, RRScreenChangeNotifyMask);
    XSelectInput(display, root, SubstructureNotifyMask | PropertyChangeMask);
    find_overlays();

    for (;;) {
        XEvent event;
        XNextEvent(display, &event);
        if (event.type == MapNotify) {
            track_overlay(event.xmap.window);
        } else if (event.type == ConfigureNotify &&
                   event.xconfigure.event == event.xconfigure.window &&
                   event.xconfigure.window != root) {
            clamp_overlay(event.xconfigure.window);
        } else if (event.type == PropertyNotify && event.xproperty.window == root) {
            if (event.xproperty.atom == clients || event.xproperty.atom == current_desktop ||
                event.xproperty.atom == workarea) find_overlays();
        } else if (randr_event && event.type == randr_event + RRScreenChangeNotify) {
            XRRUpdateConfiguration(&event);
            find_overlays();
        }
    }
}
