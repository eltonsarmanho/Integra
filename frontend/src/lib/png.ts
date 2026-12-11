export interface PngCheck {
  ok: boolean;
  /** Código no mesmo vocabulário de `errors[].code` do servidor. */
  code?: 'unsupported_type' | 'not_square' | 'resolution_too_low' | 'file_too_large';
  width?: number;
  height?: number;
}

export const LOGO_MAX_BYTES = 2 * 1024 * 1024;
export const LOGO_MIN_SIDE = 512;

const SIGNATURE = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];

/**
 * Pré-validação da logo lendo só o cabeçalho IHDR do PNG, sem decodificar a imagem.
 * O servidor repete todas as verificações, então isto serve apenas para dar retorno rápido.
 */
export function checkPngHeader(bytes: Uint8Array, size: number): PngCheck {
  if (size > LOGO_MAX_BYTES) return { ok: false, code: 'file_too_large' };
  if (bytes.length < 24 || SIGNATURE.some((b, i) => bytes[i] !== b)) return { ok: false, code: 'unsupported_type' };
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (view.getUint32(12) !== 0x49484452) return { ok: false, code: 'unsupported_type' };
  const width = view.getUint32(16);
  const height = view.getUint32(20);
  if (width !== height) return { ok: false, code: 'not_square', width, height };
  if (width < LOGO_MIN_SIDE) return { ok: false, code: 'resolution_too_low', width, height };
  return { ok: true, width, height };
}

export async function checkLogoFile(file: File): Promise<PngCheck> {
  if (file.size > LOGO_MAX_BYTES) return { ok: false, code: 'file_too_large' };
  const buf = await file.slice(0, 32).arrayBuffer();
  return checkPngHeader(new Uint8Array(buf), file.size);
}
