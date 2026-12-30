let detected: { chip: boolean; film: boolean } | null | undefined;

/** Probe once, before loading the 3D shelf or creating a renderer on the stage. */
export function graphics(): { chip: boolean; film: boolean } | null {
  if (detected !== undefined) return detected;
  const gl = document.createElement('canvas').getContext('webgl2');
  if (!gl) return detected = null;
  const info = gl.getExtension('WEBGL_debug_renderer_info');
  const name = info ? String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL)) : '';
  const film = Boolean(gl.getExtension('EXT_color_buffer_float') ?? gl.getExtension('EXT_color_buffer_half_float'));
  gl.getExtension('WEBGL_lose_context')?.loseContext();
  const isAsked = new URLSearchParams(location.search).has('look');
  return detected = { chip: isAsked || !/swiftshader|llvmpipe|software|basic render/i.test(name), film };
}
