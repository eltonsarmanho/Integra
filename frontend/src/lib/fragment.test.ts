import { afterEach, describe, expect, it } from 'vitest';
import { takeTokenFromHash } from './fragment';

afterEach(() => {
  window.history.replaceState(null, '', '/');
});

describe('takeTokenFromHash', () => {
  it('lê o token do fragmento e o apaga da URL', () => {
    window.history.replaceState(null, '', '/participante?x=1#t=SINTETICO-abc_123');
    const token = takeTokenFromHash();
    expect(token).toBe('SINTETICO-abc_123');
    expect(window.location.hash).toBe('');
    expect(window.location.pathname).toBe('/participante');
    expect(window.location.search).toBe('?x=1');
    expect(window.location.href).not.toContain('SINTETICO');
  });

  it('devolve null quando não há token', () => {
    window.history.replaceState(null, '', '/cadastro');
    expect(takeTokenFromHash()).toBeNull();
    window.history.replaceState(null, '', '/cadastro#outro=1');
    expect(takeTokenFromHash()).toBeNull();
    expect(window.location.hash).toBe('#outro=1');
  });

  it('na segunda leitura o token já não existe', () => {
    window.history.replaceState(null, '', '/cadastro#t=SINTETICO-xyz');
    expect(takeTokenFromHash()).toBe('SINTETICO-xyz');
    expect(takeTokenFromHash()).toBeNull();
  });
});
