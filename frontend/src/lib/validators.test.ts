import { describe, expect, it } from 'vitest';
import { isValidCpf, maskCpf } from './cpf';
import { isValidCnpj, maskCnpj } from './cnpj';
import { checkPngHeader } from './png';
import { toCsv } from './csv';

describe('CPF', () => {
  it('aceita CPF com dígitos verificadores corretos, com ou sem máscara', () => {
    expect(isValidCpf('529.982.247-25')).toBe(true);
    expect(isValidCpf('52998224725')).toBe(true);
  });
  it('rejeita dígito errado, tamanho errado e sequências repetidas', () => {
    expect(isValidCpf('529.982.247-26')).toBe(false);
    expect(isValidCpf('5299822472')).toBe(false);
    expect(isValidCpf('111.111.111-11')).toBe(false);
    expect(isValidCpf('')).toBe(false);
  });
  it('aplica a máscara 000.000.000-00 enquanto digita', () => {
    expect(maskCpf('5299')).toBe('529.9');
    expect(maskCpf('52998224725999')).toBe('529.982.247-25');
  });
});

describe('CNPJ', () => {
  it('aceita CNPJ válido', () => {
    expect(isValidCnpj('11.222.333/0001-81')).toBe(true);
    expect(isValidCnpj('11222333000181')).toBe(true);
  });
  it('rejeita CNPJ inválido', () => {
    expect(isValidCnpj('11.222.333/0001-82')).toBe(false);
    expect(isValidCnpj('00000000000000')).toBe(false);
    expect(isValidCnpj('123')).toBe(false);
  });
  it('aplica a máscara', () => {
    expect(maskCnpj('11222333000181')).toBe('11.222.333/0001-81');
    expect(maskCnpj('112')).toBe('11.2');
  });
});

function pngHeader(w: number, h: number): Uint8Array {
  const b = new Uint8Array(33);
  b.set([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0, 0, 0, 13, 0x49, 0x48, 0x44, 0x52]);
  const v = new DataView(b.buffer);
  v.setUint32(16, w);
  v.setUint32(20, h);
  return b;
}

describe('pré-validação da logo', () => {
  it('aceita PNG quadrado de 512 px ou mais', () => {
    expect(checkPngHeader(pngHeader(512, 512), 1000).ok).toBe(true);
  });
  it('rejeita proporção, resolução, tipo e tamanho', () => {
    expect(checkPngHeader(pngHeader(600, 512), 1000).code).toBe('not_square');
    expect(checkPngHeader(pngHeader(256, 256), 1000).code).toBe('resolution_too_low');
    expect(checkPngHeader(new Uint8Array(40), 1000).code).toBe('unsupported_type');
    expect(checkPngHeader(pngHeader(512, 512), 3 * 1024 * 1024).code).toBe('file_too_large');
  });
});

describe('CSV', () => {
  it('escapa aspas e neutraliza fórmulas', () => {
    expect(toCsv(['a'], [['=1+1'], ['x"y']])).toBe('"a"\r\n"\'=1+1"\r\n"x""y"\r\n');
  });
});
