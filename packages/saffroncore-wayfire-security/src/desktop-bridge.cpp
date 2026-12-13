// SaffronCore Project, 2026. GPL-3.0-or-later.
// Read-only state for shell policy. The compositor/PAM still enforce locking.
#include <wayfire/plugin.hpp>
#include <wayfire/core.hpp>
#include <wayfire/output.hpp>
#include <wayfire/output-layout.hpp>
#include <wayfire/plugins/common/shared-core-data.hpp>
#include <wayfire/plugins/ipc/ipc-method-repository.hpp>

class saffroncore_desktop_bridge : public wf::plugin_interface_t
{
    wf::shared_data::ref_ptr_t<wf::ipc::method_repository_t> methods;
    wf::ipc::method_callback session_state = [] (nlohmann::json)
    {
        const auto outputs = wf::get_core().output_layout->get_outputs();
        bool inhibited = outputs.empty();
        for (const auto output : outputs)
        {
            inhibited |= output->is_inhibited();
        }
        return nlohmann::json{{"locked", inhibited}, {"output-count", outputs.size()}};
    };
  public:
    void init() override
    {
        methods->register_method("saffroncore/session-state", session_state);
    }
    void fini() override
    {
        methods->unregister_method("saffroncore/session-state");
    }
};
DECLARE_WAYFIRE_PLUGIN(saffroncore_desktop_bridge);
