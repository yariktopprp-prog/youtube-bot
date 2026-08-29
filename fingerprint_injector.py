async def apply_antidetect_fingerprint(context, config: dict):
    gpu_vendor = config.get("gpu_vendor", "Google Inc. (NVIDIA)")
    gpu_renderer = config.get("gpu_renderer", "ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)")
    cpu_cores = config.get("cpu_cores", 8)
    ram_gb = config.get("ram_gb", 16)
    platform_str = config.get("platform_str", "Win32")

    js_payload = f"""
    (() => {{
        const getParamWrap = (orig) => function(param) {{
            if (param === 37445) return '{gpu_vendor}';
            if (param === 37446) return '{gpu_renderer}';
            return orig.apply(this, arguments);
        }};
        if (window.WebGLRenderingContext) {{
            WebGLRenderingContext.prototype.getParameter = getParamWrap(WebGLRenderingContext.prototype.getParameter);
        }}
        if (window.WebGL2RenderingContext) {{
            WebGL2RenderingContext.prototype.getParameter = getParamWrap(WebGL2RenderingContext.prototype.getParameter);
        }}
        Object.defineProperty(navigator, 'hardwareConcurrency', {{
            get: () => {cpu_cores},
            configurable: true
        }});
        Object.defineProperty(navigator, 'deviceMemory', {{
            get: () => {ram_gb},
            configurable: true
        }});
        Object.defineProperty(navigator, 'platform', {{
            get: () => '{platform_str}',
            configurable: true
        }});
        Object.defineProperty(navigator, 'webdriver', {{
            get: () => undefined,
            configurable: true
        }});
    }})();
    """
    await context.add_init_script(js_payload)