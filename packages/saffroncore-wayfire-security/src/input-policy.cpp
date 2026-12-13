// Original SaffronCore input preferences. GPL-3.0-or-later, 2026.
// No input-event capture, credentials, privileged helper or polling.
#include <wayfire/plugin.hpp>
#include <wayfire/core.hpp>
#include <wayfire/input-device.hpp>
#include <wayfire/signal-definitions.hpp>
#include <wayfire/util.hpp>
#include <wayfire/nonstd/wlroots-full.hpp>
#include <wayfire/plugins/common/shared-core-data.hpp>
#include <wayfire/plugins/ipc/ipc-method-repository.hpp>
#include <libinput.h>
#include <string>

class saffroncore_input_policy : public wf::plugin_interface_t
{
    wf::option_wrapper_t<bool> mouse_left;
    wf::option_wrapper_t<std::string> touchpad_hand;
    wf::option_wrapper_t<std::string> touchpad_events;
    wf::option_wrapper_t<bool> tap_drag;
    wf::option_wrapper_t<bool> touchpad_middle;
    wf::option_wrapper_t<std::string> tap_map;
    bool ready = false;
    wf::shared_data::ref_ptr_t<wf::ipc::method_repository_t> methods;
    wf::wl_idle_call deferred;
    unsigned failures = 0;
    unsigned generation = 0;
    static constexpr size_t LIMIT = 64;

    static libinput_device *pointer(wf::input_device_t *device)
    {
        auto handle = device->get_wlr_handle();
        if (handle->type != WLR_INPUT_DEVICE_POINTER || !wlr_input_device_is_libinput(handle))
            return nullptr;
        return wlr_libinput_get_device_handle(handle);
    }

    void apply()
    {
        failures = 0;
        size_t count = 0;
        for (const auto& device : wf::get_core().get_input_devices())
        {
            if (++count > LIMIT) break;
            auto dev = pointer(device.get());
            if (!dev || libinput_device_config_tap_get_finger_count(dev) <= 0) continue;
            const std::string hand = touchpad_hand;
            if (libinput_device_config_left_handed_is_available(dev))
            {
                if (hand == "left" || hand == "right" || hand == "mouse")
                    failures += libinput_device_config_left_handed_set(dev,
                        hand == "left" || (hand == "mouse" && mouse_left)) != LIBINPUT_CONFIG_STATUS_SUCCESS;
                else ++failures;
            }
            failures += libinput_device_config_tap_set_drag_enabled(dev, tap_drag ?
                LIBINPUT_CONFIG_DRAG_ENABLED : LIBINPUT_CONFIG_DRAG_DISABLED) != LIBINPUT_CONFIG_STATUS_SUCCESS;
            const std::string mapping = tap_map;
            if (mapping == "default" || mapping == "lrm" || mapping == "lmr")
                failures += libinput_device_config_tap_set_button_map(dev, mapping == "default" ?
                    libinput_device_config_tap_get_default_button_map(dev) :
                    (mapping == "lrm" ? LIBINPUT_CONFIG_TAP_MAP_LRM : LIBINPUT_CONFIG_TAP_MAP_LMR))
                    != LIBINPUT_CONFIG_STATUS_SUCCESS;
            else ++failures;
            if (libinput_device_config_middle_emulation_is_available(dev))
                failures += libinput_device_config_middle_emulation_set_enabled(dev, touchpad_middle ?
                    LIBINPUT_CONFIG_MIDDLE_EMULATION_ENABLED : LIBINPUT_CONFIG_MIDDLE_EMULATION_DISABLED)
                    != LIBINPUT_CONFIG_STATUS_SUCCESS;
            const std::string events = touchpad_events;
            uint32_t mode = LIBINPUT_CONFIG_SEND_EVENTS_ENABLED;
            if (events == "disabled") mode = LIBINPUT_CONFIG_SEND_EVENTS_DISABLED;
            else if (events == "disabled-on-external-mouse") mode = LIBINPUT_CONFIG_SEND_EVENTS_DISABLED_ON_EXTERNAL_MOUSE;
            else if (events != "enabled") { ++failures; continue; }
            failures += libinput_device_config_send_events_set_mode(dev, mode) != LIBINPUT_CONFIG_STATUS_SUCCESS;
        }
        ++generation;
    }

    // Run after the compositor's ordinary option reload. Multiple signals in
    // one event-loop turn share one callback; no timer or per-frame work.
    wf::signal::connection_t<wf::reload_config_signal> reloaded = [this] (auto*) { deferred.run_once(); };
    wf::signal::connection_t<wf::input_device_added_signal> added = [this] (auto*) { deferred.run_once(); };
    wf::signal::connection_t<wf::input_device_removed_signal> removed = [this] (auto*) { deferred.run_once(); };

    wf::ipc::method_callback state = [this] (nlohmann::json)
    {
        if (!ready) return nlohmann::json{{"error", "New input settings need a fresh login"}};
        auto devices = nlohmann::json::array();
        size_t count = 0;
        bool truncated = false;
        for (const auto& device : wf::get_core().get_input_devices())
        {
            if (++count > LIMIT) { truncated = true; break; }
            auto dev = pointer(device.get());
            if (!dev) continue;
            bool touchpad = libinput_device_config_tap_get_finger_count(dev) > 0;
            const char *raw_name = libinput_device_get_name(dev);
            nlohmann::json item = {
                {"name", std::string(raw_name ? raw_name : "Pointer").substr(0, 256)},
                {"kind", touchpad ? "touchpad" : "mouse"},
                {"speed", libinput_device_config_accel_get_speed(dev)},
                {"accel-profile", libinput_device_config_accel_get_profile(dev)},
                {"accel-supported", libinput_device_config_accel_is_available(dev) != 0},
                {"left-handed", libinput_device_config_left_handed_get(dev) != 0},
                {"left-handed-supported", libinput_device_config_left_handed_is_available(dev) != 0},
                {"natural-scroll", libinput_device_config_scroll_get_natural_scroll_enabled(dev) != 0},
                {"natural-scroll-supported", libinput_device_config_scroll_has_natural_scroll(dev) != 0},
                {"middle-emulation", libinput_device_config_middle_emulation_get_enabled(dev)},
                {"send-events", libinput_device_config_send_events_get_mode(dev)},
            };
            if (touchpad)
            {
                item["tap-to-click"] = libinput_device_config_tap_get_enabled(dev);
                item["tap-and-drag"] = libinput_device_config_tap_get_drag_enabled(dev);
                item["tap-button-map"] = libinput_device_config_tap_get_button_map(dev);
                item["drag-lock"] = libinput_device_config_tap_get_drag_lock_enabled(dev);
                item["disable-while-typing"] = libinput_device_config_dwt_get_enabled(dev);
                item["click-method"] = libinput_device_config_click_get_method(dev);
                item["scroll-method"] = libinput_device_config_scroll_get_method(dev);
            }
            devices.push_back(std::move(item));
        }
        return nlohmann::json{{"devices", devices}, {"generation", generation},
            {"pending", deferred.is_connected()}, {"failures", failures}, {"truncated", truncated}};
    };

  public:
    void init() override
    {
        methods->register_method("saffroncore/input-state", state);
        // A pre-alpha18 session may see a new plugin list during an upgrade.
        // Its metadata was loaded at startup. Do not let option_wrapper abort
        // the entire desktop when the new options are absent or mistyped.
        auto& config = wf::get_core().config;
        if (!config.get_option<bool>("input/left_handed_mode") ||
            !config.get_option<std::string>("saffroncore-input/touchpad_hand") ||
            !config.get_option<std::string>("saffroncore-input/touchpad_events") ||
            !config.get_option<bool>("saffroncore-input/tap_drag") ||
            !config.get_option<bool>("saffroncore-input/touchpad_middle") ||
            !config.get_option<std::string>("saffroncore-input/tap_map")) return;
        mouse_left.load_option("input/left_handed_mode");
        touchpad_hand.load_option("saffroncore-input/touchpad_hand");
        touchpad_events.load_option("saffroncore-input/touchpad_events");
        tap_drag.load_option("saffroncore-input/tap_drag");
        touchpad_middle.load_option("saffroncore-input/touchpad_middle");
        tap_map.load_option("saffroncore-input/tap_map");
        ready = true;
        deferred.set_callback([this] () { apply(); });
        wf::get_core().connect(&reloaded);
        wf::get_core().connect(&added);
        wf::get_core().connect(&removed);
        deferred.run_once();
    }
    void fini() override
    {
        deferred.disconnect();
        reloaded.disconnect(); added.disconnect(); removed.disconnect();
        methods->unregister_method("saffroncore/input-state");
    }
};
DECLARE_WAYFIRE_PLUGIN(saffroncore_input_policy);
