// SaffronCore Project, 2026. GPL-3.0-or-later.
// Finish software rasterization before the compositor submits the frame.
// No effect hook or direct-scanout restriction on hardware renderers.
#include <wayfire/per-output-plugin.hpp>
#include <wayfire/output.hpp>
#include <wayfire/opengl.hpp>
#include <wayfire/render-manager.hpp>
#include <wayfire/util/log.hpp>
#include <algorithm>
#include <cctype>
#include <string>

class saffroncore_software_sync : public wf::per_output_plugin_instance_t
{
    wf::option_wrapper_t<bool> enabled{"saffroncore-software-sync/enabled"};
    bool software = false;
    bool registered = false;
    wf::effect_hook_t finish_frame = [] ()
    {
        OpenGL::render_begin();
        glFinish();
        OpenGL::render_end();
    };
    void configure()
    {
        const bool needed = software && enabled;
        if (needed == registered)
        {
            return;
        }
        if (needed)
        {
            output->render->add_effect(&finish_frame, wf::OUTPUT_EFFECT_OVERLAY);
        } else
        {
            output->render->rem_effect(&finish_frame);
        }
        registered = needed;
        output->render->damage_whole();
    }
  public:
    void init() override
    {
        OpenGL::render_begin();
        const auto value = glGetString(GL_RENDERER);
        std::string renderer = value ? reinterpret_cast<const char*>(value) : "";
        OpenGL::render_end();
        std::transform(renderer.begin(), renderer.end(), renderer.begin(),
            [] (unsigned char ch) { return std::tolower(ch); });
        software = renderer.find("llvmpipe") != std::string::npos ||
            renderer.find("softpipe") != std::string::npos;
        enabled.set_callback([this] () { configure(); });
        configure();
        if (registered)
        {
            LOGI("SaffronCore software frame synchronization enabled on ", output->to_string());
        }
    }
    void fini() override
    {
        if (registered)
        {
            output->render->rem_effect(&finish_frame);
            registered = false;
        }
    }
};

DECLARE_WAYFIRE_PLUGIN(wf::per_output_plugin_t<saffroncore_software_sync>);
