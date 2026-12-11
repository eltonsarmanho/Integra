/**
 * O token do link chega no fragmento da URL (`#t=...`), que o navegador não envia ao servidor.
 * Ele é lido uma única vez, apagado do histórico com replaceState e mantido só em memória.
 */
export function takeTokenFromHash(): string | null {
  const hash = window.location.hash;
  if (!hash || hash.length < 2) return null;
  const params = new URLSearchParams(hash.slice(1));
  const token = params.get('t');
  if (token !== null) {
    params.delete('t');
    const rest = params.toString();
    const clean = `${window.location.pathname}${window.location.search}${rest ? `#${rest}` : ''}`;
    window.history.replaceState(window.history.state, '', clean);
  }
  return token && token.length > 0 ? token : null;
}
