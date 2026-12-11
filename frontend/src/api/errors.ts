/**
 * Erros da API seguem RFC 9457 (application/problem+json) com o campo `code`.
 * As mensagens exibidas vêm sempre destas tabelas e nunca de `detail`,
 * porque o servidor pode ecoar valores recebidos.
 */

export interface FieldError {
  field: string;
  code: string;
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly errors: FieldError[];
  readonly retryAfterSeconds: number | null;
  readonly correlationId: string | null;

  constructor(init: {
    status: number;
    code: string;
    errors?: FieldError[];
    retryAfterSeconds?: number | null;
    correlationId?: string | null;
  }) {
    super(`api_error:${init.code}`);
    this.name = 'ApiError';
    this.status = init.status;
    this.code = init.code;
    this.errors = init.errors ?? [];
    this.retryAfterSeconds = init.retryAfterSeconds ?? null;
    this.correlationId = init.correlationId ?? null;
  }
}

const BY_CODE: Record<string, string> = {
  invalid_link: 'Este link não é válido ou já foi usado. Peça um novo link a quem enviou o convite.',
  link_expired: 'Este link venceu. Peça um novo link a quem enviou o convite.',
  cpf_confirmation_required: 'Para continuar, confirme o seu CPF.',
  csrf_failed: 'Sua sessão precisa ser renovada. Abra o link novamente ou entre outra vez.',
  unauthorized: 'Sua sessão terminou. Abra o link novamente ou entre outra vez.',
  forbidden_scope: 'Você não tem permissão para esta ação.',
  forbidden: 'Você não tem permissão para esta ação.',
  consent_required: 'Para continuar, é preciso registrar o consentimento no Termo.',
  not_found: 'Não encontramos o que você procurou.',
  participant_paused: 'A sua participação está em pausa.',
  participant_withdrawn: 'A sua participação já foi encerrada.',
  idempotency_conflict: 'Esta ação já foi enviada com outros dados. Recarregue a página e tente de novo.',
  request_in_progress: 'Esta ação ainda está em andamento. Aguarde alguns instantes.',
  invalid_state: 'Esta ação não é possível no estado atual.',
  precondition_failed: 'O texto vigente mudou. Recarregue a página para ler a versão atual.',
  notice_version_outdated: 'O Termo foi atualizado. Recarregue a página para ler a versão atual.',
  catalog_version_mismatch: 'O questionário foi atualizado. Recarregue a página para continuar.',
  rate_limited: 'Muitas tentativas em pouco tempo. Aguarde um pouco e tente de novo.',
  validation_error: 'Alguns campos precisam de correção.',
  invalid_cpf: 'O CPF informado não é válido. Confira os números.',
  already_consented: 'O consentimento já foi registrado.',
  acceptance_required: 'Marque todos os aceites obrigatórios para continuar.',
  draft_expired: 'O rascunho venceu. É preciso recomeçar o preenchimento.',
  incomplete_assessment: 'Ainda há módulos sem resposta. Conclua todos antes de finalizar.',
  form_not_available: 'Este formulário não está disponível no momento.',
  invalid_cnpj: 'O CNPJ informado não é válido. Confira os números.',
  invalid_logo: 'A logo não atende aos requisitos. Envie um PNG quadrado de pelo menos 512 por 512 pixels.',
  commitment_required: 'A empresa ainda não assinou o Termo de Compromisso vigente.',
  company_not_approved: 'A empresa ainda não foi aprovada.',
  aggregate_scope_blocked: 'Este indicador não pode ser exibido por proteção de privacidade.',
  service_unavailable: 'O serviço está indisponível agora. Tente novamente em instantes.',
  internal_error: 'Ocorreu um erro inesperado. Tente novamente em instantes.',
  invalid_credentials: 'E-mail ou senha incorretos.',
  invalid_totp: 'O código de verificação não confere.',
  mfa_required: 'Informe o código de verificação em duas etapas.',
  invalid_step: 'Esta etapa não existe nesta versão.',
  confirmation_required: 'É preciso confirmar a ação.',
  network_error: 'Não foi possível falar com o servidor. Verifique sua conexão e tente de novo.',
  invalid_response: 'O servidor devolveu uma resposta inesperada.',
};

const BY_STATUS: Record<number, string> = {
  400: 'A solicitação não pôde ser processada.',
  401: BY_CODE.unauthorized as string,
  403: BY_CODE.forbidden as string,
  404: BY_CODE.not_found as string,
  409: BY_CODE.invalid_state as string,
  410: 'Este conteúdo expirou.',
  412: BY_CODE.precondition_failed as string,
  422: BY_CODE.validation_error as string,
  429: BY_CODE.rate_limited as string,
  503: BY_CODE.service_unavailable as string,
};

const FIELD_CODES: Record<string, string> = {
  required: 'Campo obrigatório.',
  sector_total_mismatch: 'A soma dos setores precisa ser igual ao total de colaboradores.',
  step_not_viewed: 'Leia todas as etapas do Termo antes de aceitar.',
  invalid_email: 'Informe um e-mail válido.',
  invalid_phone: 'Informe um telefone com DDD.',
  invalid_cnpj: 'O CNPJ informado não é válido.',
  invalid_option: 'Escolha uma das opções apresentadas.',
  out_of_range: 'O valor está fora da faixa permitida.',
  other_text_required: 'Descreva a opção "Outros".',
  exclusive_option: 'Esta opção não pode ser combinada com as demais.',
  unsupported_type: 'O arquivo precisa ser uma imagem PNG.',
  not_square: 'A imagem precisa ser quadrada (proporção 1:1).',
  resolution_too_low: 'A imagem precisa ter pelo menos 512 por 512 pixels.',
  file_too_large: 'O arquivo é grande demais. O limite é de 2 MiB.',
};

export function messageForCode(code: string, status?: number): string {
  return BY_CODE[code] ?? (status !== undefined ? BY_STATUS[status] : undefined) ?? BY_CODE.internal_error!;
}

export function messageForFieldCode(code: string): string {
  return FIELD_CODES[code] ?? BY_CODE[code] ?? 'Valor inválido. Confira este campo.';
}

/** Mensagem pt-BR segura para qualquer erro, inclusive os que não vêm da API. */
export function messageForError(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.status === 429 && err.retryAfterSeconds) {
      return `${BY_CODE.rate_limited} Tente de novo em cerca de ${formatWait(err.retryAfterSeconds)}.`;
    }
    return messageForCode(err.code, err.status);
  }
  return BY_CODE.internal_error!;
}

export function formatWait(seconds: number): string {
  if (seconds < 90) return `${Math.max(1, Math.round(seconds))} segundos`;
  const minutes = Math.ceil(seconds / 60);
  return minutes === 1 ? '1 minuto' : `${minutes} minutos`;
}
