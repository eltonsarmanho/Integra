-- ============================================================================
-- 1. CADASTRO DA EMPRESA
-- ============================================================================
CREATE TABLE empresa (
  id_empresa          uuid            NOT NULL DEFAULT gen_random_uuid(),
  cnpj                char(14)        NOT NULL,
  razao_social        varchar(200)    NOT NULL,
  nome_fantasia       varchar(200),
  cnae_principal      varchar(10),
  setor               varchar(120),
  porte               porte_enum,
  site                varchar(255),
  telefone_e164       varchar(20),
  endereco            varchar(400),
  total_colaboradores integer         NOT NULL,
  inicio_previsto     date,
  duracao_dias        smallint        NOT NULL DEFAULT 90,
  status              empresa_status  NOT NULL DEFAULT 'onboarding',
  criado_em           timestamptz(3)  NOT NULL DEFAULT now(),
  atualizado_em       timestamptz(3)  NOT NULL DEFAULT now(),
  CONSTRAINT pk_empresa              PRIMARY KEY (id_empresa),
  CONSTRAINT uq_empresa_cnpj         UNIQUE (cnpj),
  CONSTRAINT ck_empresa_cnpj         CHECK (cnpj ~ '^[0-9]{14}$'),
  CONSTRAINT ck_empresa_total        CHECK (total_colaboradores >= 1),
  CONSTRAINT ck_empresa_duracao      CHECK (duracao_dias > 0),
  CONSTRAINT ck_empresa_tel          CHECK (telefone_e164 IS NULL
                                            OR telefone_e164 ~ '^\+[1-9][0-9]{10,14}$'),
  CONSTRAINT ck_empresa_site         CHECK (site IS NULL OR site ~ '^https?://')
);

CREATE TABLE logo_empresa (
  id_logo_empresa uuid           NOT NULL DEFAULT gen_random_uuid(),
  id_empresa      uuid           NOT NULL,
  storage_path    varchar(500)   NOT NULL,
  mime_type       varchar(100)   NOT NULL DEFAULT 'image/png',
  largura_px      smallint       NOT NULL,
  altura_px       smallint       NOT NULL,
  sha256          char(64)       NOT NULL,
  validada        boolean        NOT NULL DEFAULT false,
  criado_em       timestamptz(3) NOT NULL DEFAULT now(),
  CONSTRAINT pk_logo_empresa        PRIMARY KEY (id_logo_empresa),
  CONSTRAINT uq_logo_empresa_empresa UNIQUE (id_empresa),
  CONSTRAINT fk_logo_empresa_empresa FOREIGN KEY (id_empresa)
    REFERENCES empresa (id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_logo_quadrada  CHECK (largura_px = altura_px),
  CONSTRAINT ck_logo_resolucao CHECK (largura_px >= 512),
  CONSTRAINT ck_logo_png       CHECK (mime_type = 'image/png'),
  CONSTRAINT ck_logo_sha       CHECK (sha256 ~ '^[0-9a-f]{64}$')
);

CREATE TABLE setor_empresa (
  id_setor_empresa    uuid           NOT NULL DEFAULT gen_random_uuid(),
  id_empresa          uuid           NOT NULL,
  nome                varchar(120)   NOT NULL,
  qtd_colaboradores   integer        NOT NULL DEFAULT 0,
  criado_em           timestamptz(3) NOT NULL DEFAULT now(),
  CONSTRAINT pk_setor_empresa        PRIMARY KEY (id_setor_empresa),
  CONSTRAINT uq_setor_empresa_nome   UNIQUE (id_empresa, nome),
  CONSTRAINT fk_setor_empresa_empresa FOREIGN KEY (id_empresa)
    REFERENCES empresa (id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_setor_empresa_qtd    CHECK (qtd_colaboradores >= 0)
);
CREATE INDEX ix_setor_empresa_empresa ON setor_empresa (id_empresa);

CREATE TABLE contato_empresa (
  id_contato_empresa uuid           NOT NULL DEFAULT gen_random_uuid(),
  id_empresa         uuid           NOT NULL,
  papel              papel_contato  NOT NULL,
  nome               varchar(200)   NOT NULL,
  cargo              varchar(120),
  email              varchar(255)   NOT NULL,
  telefone_e164      varchar(20),
  criado_em          timestamptz(3) NOT NULL DEFAULT now(),
  CONSTRAINT pk_contato_empresa       PRIMARY KEY (id_contato_empresa),
  CONSTRAINT uq_contato_empresa_papel UNIQUE (id_empresa, papel),
  CONSTRAINT fk_contato_empresa_empresa FOREIGN KEY (id_empresa)
    REFERENCES empresa (id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_contato_empresa_email CHECK (email ~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]{2,}$'),
  CONSTRAINT ck_contato_empresa_tel   CHECK (telefone_e164 IS NULL
                                             OR telefone_e164 ~ '^\+[1-9][0-9]{10,14}$')
);
CREATE INDEX ix_contato_empresa_empresa ON contato_empresa (id_empresa);

CREATE TABLE aceite_lgpd (
  id_aceite_lgpd uuid           NOT NULL DEFAULT gen_random_uuid(),
  id_empresa     uuid           NOT NULL,
  tipo           aceite_tipo    NOT NULL,
  versao_termo   varchar(30)    NOT NULL,
  aceito_em      timestamptz(3) NOT NULL DEFAULT now(),
  ip_origem      inet,
  user_agent     varchar(400),
  CONSTRAINT pk_aceite_lgpd             PRIMARY KEY (id_aceite_lgpd),
  CONSTRAINT uq_aceite_lgpd_empresa_tipo_versao UNIQUE (id_empresa, tipo, versao_termo),
  CONSTRAINT fk_aceite_lgpd_empresa     FOREIGN KEY (id_empresa)
    REFERENCES empresa (id_empresa) ON DELETE CASCADE
);
CREATE INDEX ix_aceite_lgpd_empresa ON aceite_lgpd (id_empresa);

CREATE TABLE config_piloto (
  id_empresa              uuid           NOT NULL,
  tem_programa_bemestar   boolean        NOT NULL DEFAULT false,
  programa_bemestar_nome  varchar(200),
  restricao_whatsapp      boolean        NOT NULL DEFAULT false,
  restricao_whatsapp_desc varchar(500),
  criado_em               timestamptz(3) NOT NULL DEFAULT now(),
  CONSTRAINT pk_config_piloto            PRIMARY KEY (id_empresa),
  CONSTRAINT fk_config_piloto_empresa    FOREIGN KEY (id_empresa)
    REFERENCES empresa (id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_config_piloto_programa   CHECK (NOT tem_programa_bemestar
                                                OR programa_bemestar_nome IS NOT NULL),
  CONSTRAINT ck_config_piloto_whats      CHECK (NOT restricao_whatsapp
                                                OR restricao_whatsapp_desc IS NOT NULL)
);

CREATE TABLE config_piloto_canal (
  id_empresa uuid       NOT NULL,
  canal      canal_enum NOT NULL,
  CONSTRAINT pk_config_piloto_canal   PRIMARY KEY (id_empresa, canal),
  CONSTRAINT fk_config_piloto_canal_empresa FOREIGN KEY (id_empresa)
    REFERENCES empresa (id_empresa) ON DELETE CASCADE
);

-- ============================================================================
-- 2. CICLO DO PILOTO
-- ============================================================================
CREATE TABLE ciclo_piloto (
  id_ciclo_piloto uuid           NOT NULL DEFAULT gen_random_uuid(),
  id_empresa      uuid           NOT NULL,
  codigo          varchar(40)    NOT NULL,
  fase            varchar(40)    NOT NULL DEFAULT 'SONO',
  inicio          date           NOT NULL,
  duracao_dias    smallint       NOT NULL DEFAULT 90,
  status          ciclo_status   NOT NULL DEFAULT 'planejado',
  criado_em       timestamptz(3) NOT NULL DEFAULT now(),
  CONSTRAINT pk_ciclo_piloto          PRIMARY KEY (id_ciclo_piloto),
  CONSTRAINT uq_ciclo_piloto_codigo   UNIQUE (id_empresa, codigo),
  CONSTRAINT uq_ciclo_piloto_tenant   UNIQUE (id_ciclo_piloto, id_empresa),
  CONSTRAINT fk_ciclo_piloto_empresa  FOREIGN KEY (id_empresa)
    REFERENCES empresa (id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_ciclo_piloto_duracao  CHECK (duracao_dias > 0)
);
CREATE INDEX ix_ciclo_piloto_empresa_status ON ciclo_piloto (id_empresa, status);

-- ============================================================================
-- 3. PARTICIPANTE
-- ============================================================================
CREATE TABLE colaborador (
  id_colaborador uuid               NOT NULL DEFAULT gen_random_uuid(),
  id_empresa     uuid               NOT NULL,
  cpf_hash       char(64)           NOT NULL,
  telefone_e164  varchar(20)        NOT NULL,
  status         colaborador_status NOT NULL DEFAULT 'ativo',
  criado_em      timestamptz(3)     NOT NULL DEFAULT now(),
  CONSTRAINT pk_colaborador            PRIMARY KEY (id_colaborador),
  CONSTRAINT uq_colaborador_tenant     UNIQUE (id_colaborador, id_empresa),
  CONSTRAINT uq_colaborador_cpf        UNIQUE (cpf_hash),
  CONSTRAINT uq_colaborador_telefone   UNIQUE (telefone_e164),
  CONSTRAINT fk_colaborador_empresa    FOREIGN KEY (id_empresa)
    REFERENCES empresa (id_empresa) ON DELETE RESTRICT,
  CONSTRAINT ck_colaborador_cpf        CHECK (cpf_hash ~ '^[0-9a-f]{64}$'),
  CONSTRAINT ck_colaborador_tel        CHECK (telefone_e164 ~ '^\+[1-9][0-9]{10,14}$')
);
CREATE INDEX ix_colaborador_empresa_status ON colaborador (id_empresa, status);

CREATE TABLE colaborador_horario_pref (
  id_colaborador uuid         NOT NULL,
  horario        horario_pref NOT NULL,
  CONSTRAINT pk_colaborador_horario_pref PRIMARY KEY (id_colaborador, horario),
  CONSTRAINT fk_colaborador_horario_pref_colaborador FOREIGN KEY (id_colaborador)
    REFERENCES colaborador (id_colaborador) ON DELETE CASCADE
);

CREATE TABLE identificacao_pii (
  id_colaborador   uuid           NOT NULL,
  nome_exibicao    varchar(200)   NOT NULL,
  cpf_cifrado      bytea          NOT NULL,
  telefone_cifrado bytea          NOT NULL,
  email_cifrado    bytea,
  criado_em        timestamptz(3) NOT NULL DEFAULT now(),
  atualizado_em    timestamptz(3) NOT NULL DEFAULT now(),
  CONSTRAINT pk_identificacao_pii PRIMARY KEY (id_colaborador),
  CONSTRAINT fk_identificacao_pii_colaborador FOREIGN KEY (id_colaborador)
    REFERENCES colaborador (id_colaborador) ON DELETE CASCADE
);

CREATE TABLE consentimento (
  id_consentimento uuid           NOT NULL DEFAULT gen_random_uuid(),
  id_colaborador   uuid           NOT NULL,
  termo            termo_enum     NOT NULL,
  versao_termo     varchar(30)    NOT NULL,
  concedido        boolean        NOT NULL,
  registrado_em    timestamptz(3) NOT NULL DEFAULT now(),
  revogado_em      timestamptz(3),
  CONSTRAINT pk_consentimento PRIMARY KEY (id_consentimento),
  CONSTRAINT uq_consentimento_colaborador_termo_versao
    UNIQUE (id_colaborador, termo, versao_termo),
  CONSTRAINT fk_consentimento_colaborador FOREIGN KEY (id_colaborador)
    REFERENCES colaborador (id_colaborador) ON DELETE CASCADE,
  CONSTRAINT ck_consentimento_revogacao CHECK (revogado_em IS NULL
                                               OR revogado_em >= registrado_em)
);
CREATE INDEX ix_consentimento_colaborador ON consentimento (id_colaborador);

CREATE TABLE colaborador_ciclo (
  id_colaborador_ciclo uuid  NOT NULL DEFAULT gen_random_uuid(),
  id_colaborador       uuid  NOT NULL,
  id_ciclo_piloto      uuid  NOT NULL,
  id_empresa           uuid  NOT NULL,
  id_setor_empresa     uuid,
  matriculado_em       date  NOT NULL,
  desligado_em         date,
  CONSTRAINT pk_colaborador_ciclo PRIMARY KEY (id_colaborador_ciclo),
  CONSTRAINT uq_colaborador_ciclo UNIQUE (id_colaborador, id_ciclo_piloto),
  CONSTRAINT fk_colaborador_ciclo_colaborador FOREIGN KEY (id_colaborador, id_empresa)
    REFERENCES colaborador (id_colaborador, id_empresa) ON DELETE CASCADE,
  CONSTRAINT fk_colaborador_ciclo_ciclo FOREIGN KEY (id_ciclo_piloto, id_empresa)
    REFERENCES ciclo_piloto (id_ciclo_piloto, id_empresa) ON DELETE CASCADE,
  CONSTRAINT fk_colaborador_ciclo_setor FOREIGN KEY (id_setor_empresa)
    REFERENCES setor_empresa (id_setor_empresa) ON DELETE SET NULL,
  CONSTRAINT ck_colaborador_ciclo_datas CHECK (desligado_em IS NULL
                                               OR desligado_em >= matriculado_em)
);
CREATE INDEX ix_colaborador_ciclo_ciclo_setor ON colaborador_ciclo (id_ciclo_piloto, id_setor_empresa);
CREATE INDEX ix_colaborador_ciclo_setor       ON colaborador_ciclo (id_setor_empresa);

-- ============================================================================
-- 4. CATÁLOGO DE PERGUNTAS
-- Removida a coluna gerada codigo_vigente: substituída por índice parcial.
-- ============================================================================
CREATE TABLE pergunta (
  id_pergunta       uuid           NOT NULL DEFAULT gen_random_uuid(),
  instrumento       varchar(20)    NOT NULL DEFAULT 'T0',
  codigo            varchar(15)    NOT NULL,
  etapa             smallint       NOT NULL,
  ordem             smallint       NOT NULL,
  texto             varchar(500)   NOT NULL,
  tipo              tipo_item      NOT NULL,
  obrigatoria       boolean        NOT NULL DEFAULT true,
  ajuda             varchar(500),
  nota              varchar(500),
  condicional_de    varchar(15),
  condicional_valor varchar(100),
  ativo             boolean        NOT NULL DEFAULT true,
  vigencia_inicio   date           NOT NULL,
  vigencia_fim      date,
  CONSTRAINT pk_pergunta        PRIMARY KEY (id_pergunta),
  CONSTRAINT uq_pergunta_codigo UNIQUE (instrumento, codigo, vigencia_inicio),
  CONSTRAINT ck_pergunta_etapa  CHECK (etapa BETWEEN 1 AND 10),
  CONSTRAINT ck_pergunta_ordem  CHECK (ordem > 0),
  CONSTRAINT ck_pergunta_vigencia CHECK (vigencia_fim IS NULL
                                         OR vigencia_fim > vigencia_inicio)
);
CREATE INDEX ix_pergunta_busca ON pergunta (instrumento, etapa, ordem, ativo);
CREATE UNIQUE INDEX uq_pergunta_vigente
  ON pergunta (instrumento, codigo)
  WHERE vigencia_fim IS NULL;

CREATE TABLE opcao_resposta (
  id_opcao_resposta uuid          NOT NULL DEFAULT gen_random_uuid(),
  id_pergunta       uuid          NOT NULL,
  rotulo            varchar(200)  NOT NULL,
  valor_numerico    numeric(6,2),
  ordem             smallint      NOT NULL,
  exclusiva         boolean       NOT NULL DEFAULT false,
  CONSTRAINT pk_opcao_resposta PRIMARY KEY (id_opcao_resposta),
  CONSTRAINT uq_opcao_resposta_pergunta UNIQUE (id_opcao_resposta, id_pergunta),
  CONSTRAINT uq_opcao_resposta_ordem    UNIQUE (id_pergunta, ordem),
  CONSTRAINT uq_opcao_resposta_rotulo   UNIQUE (id_pergunta, rotulo),
  CONSTRAINT fk_opcao_resposta_pergunta FOREIGN KEY (id_pergunta)
    REFERENCES pergunta (id_pergunta) ON DELETE CASCADE
);

-- ============================================================================
-- 5. AVALIAÇÕES (T0 / T1 / T2)
-- ============================================================================
CREATE TABLE avaliacao (
  id_avaliacao       uuid             NOT NULL DEFAULT gen_random_uuid(),
  id_colaborador     uuid             NOT NULL,
  id_ciclo_piloto    uuid             NOT NULL,
  id_empresa         uuid             NOT NULL,
  tipo               avaliacao_tipo   NOT NULL,
  status             avaliacao_status NOT NULL DEFAULT 'em_andamento',
  iniciada_em        timestamptz(3)   NOT NULL DEFAULT now(),
  concluida_em       timestamptz(3),
  epworth_total      smallint,
  modulos_concluidos smallint         NOT NULL DEFAULT 0,
  CONSTRAINT pk_avaliacao PRIMARY KEY (id_avaliacao),
  CONSTRAINT uq_avaliacao_colaborador_ciclo_tipo
    UNIQUE (id_colaborador, id_ciclo_piloto, tipo),
  CONSTRAINT fk_avaliacao_colaborador FOREIGN KEY (id_colaborador, id_empresa)
    REFERENCES colaborador (id_colaborador, id_empresa) ON DELETE CASCADE,
  CONSTRAINT fk_avaliacao_ciclo FOREIGN KEY (id_ciclo_piloto, id_empresa)
    REFERENCES ciclo_piloto (id_ciclo_piloto, id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_avaliacao_epworth   CHECK (epworth_total IS NULL
                                           OR epworth_total BETWEEN 0 AND 24),
  CONSTRAINT ck_avaliacao_modulos   CHECK (modulos_concluidos BETWEEN 0 AND 5),
  CONSTRAINT ck_avaliacao_conclusao CHECK (status <> 'concluida'
                                           OR concluida_em IS NOT NULL)
);
CREATE INDEX ix_avaliacao_ciclo_tipo_status ON avaliacao (id_ciclo_piloto, tipo, status);
CREATE INDEX ix_avaliacao_colaborador_tipo  ON avaliacao (id_colaborador, tipo);

CREATE TABLE resposta (
  id_resposta     uuid           NOT NULL DEFAULT gen_random_uuid(),
  id_avaliacao    uuid           NOT NULL,
  id_pergunta     uuid           NOT NULL,
  valor_numero    numeric(8,2),
  valor_hora      time,
  valor_hora2     time,
  valor_texto     varchar(1000),
  valor_booleano  boolean,
  respondido_em   timestamptz(3) NOT NULL DEFAULT now(),
  CONSTRAINT pk_resposta PRIMARY KEY (id_resposta),
  CONSTRAINT uq_resposta_avaliacao_pergunta UNIQUE (id_avaliacao, id_pergunta),
  CONSTRAINT uq_resposta_id_pergunta        UNIQUE (id_resposta, id_pergunta),
  CONSTRAINT fk_resposta_avaliacao FOREIGN KEY (id_avaliacao)
    REFERENCES avaliacao (id_avaliacao) ON DELETE CASCADE,
  CONSTRAINT fk_resposta_pergunta FOREIGN KEY (id_pergunta)
    REFERENCES pergunta (id_pergunta) ON DELETE RESTRICT,
  -- booleano não se soma em PostgreSQL: cast explícito para inteiro
  CONSTRAINT ck_resposta_valor_unico CHECK (
    ((valor_numero   IS NOT NULL)::int +
     (valor_hora     IS NOT NULL)::int +
     (valor_hora2    IS NOT NULL)::int +
     (valor_texto    IS NOT NULL)::int +
     (valor_booleano IS NOT NULL)::int) <= 1)
);
CREATE INDEX ix_resposta_pergunta ON resposta (id_pergunta);

CREATE TABLE resposta_opcao (
  id_resposta       uuid NOT NULL,
  id_opcao_resposta uuid NOT NULL,
  id_pergunta       uuid NOT NULL,
  CONSTRAINT pk_resposta_opcao PRIMARY KEY (id_resposta, id_opcao_resposta),
  CONSTRAINT fk_resposta_opcao_resposta FOREIGN KEY (id_resposta, id_pergunta)
    REFERENCES resposta (id_resposta, id_pergunta) ON DELETE CASCADE,
  CONSTRAINT fk_resposta_opcao_opcao FOREIGN KEY (id_opcao_resposta, id_pergunta)
    REFERENCES opcao_resposta (id_opcao_resposta, id_pergunta) ON DELETE RESTRICT
);
CREATE INDEX ix_resposta_opcao_opcao_pergunta ON resposta_opcao (id_opcao_resposta, id_pergunta);

-- ============================================================================
-- 6. CHECK-INS DIÁRIOS
-- Inclui os contadores de estado exigidos pela especificação v1.1 (seção 13)
-- ============================================================================
CREATE TABLE item_checkin (
  id_item_checkin  uuid           NOT NULL DEFAULT gen_random_uuid(),
  codigo           varchar(30)    NOT NULL,
  texto            varchar(500)   NOT NULL,
  tipo             tipo_item      NOT NULL,
  cadencia         cadencia_enum  NOT NULL,
  dia_semana       smallint,
  ordem            smallint       NOT NULL,
  obrigatorio      boolean        NOT NULL DEFAULT true,
  ativo            boolean        NOT NULL DEFAULT true,
  id_pergunta      uuid,
  dimensao         dimensao_enum,
  nivel_escada     smallint,
  CONSTRAINT pk_item_checkin        PRIMARY KEY (id_item_checkin),
  CONSTRAINT uq_item_checkin_codigo UNIQUE (codigo),
  CONSTRAINT fk_item_checkin_pergunta FOREIGN KEY (id_pergunta)
    REFERENCES pergunta (id_pergunta) ON DELETE SET NULL,
  CONSTRAINT ck_item_checkin_dia CHECK (
    (cadencia = 'ROTATIVO_DIA_SEMANA' AND dia_semana BETWEEN 0 AND 6)
    OR (cadencia <> 'ROTATIVO_DIA_SEMANA' AND dia_semana IS NULL)),
  CONSTRAINT ck_item_checkin_nivel CHECK (nivel_escada IS NULL OR nivel_escada >= 1)
);
CREATE INDEX ix_item_checkin_cadencia ON item_checkin (cadencia, dia_semana, ordem, ativo);
COMMENT ON COLUMN item_checkin.dia_semana   IS '0=domingo .. 6=sábado';
COMMENT ON COLUMN item_checkin.dimensao     IS 'dimensão da escada, para sondas condicionais';
COMMENT ON COLUMN item_checkin.nivel_escada IS 'posição na escada da sonda';

CREATE TABLE opcao_checkin (
  id_opcao_checkin uuid          NOT NULL DEFAULT gen_random_uuid(),
  id_item_checkin  uuid          NOT NULL,
  rotulo           varchar(200)  NOT NULL,
  valor_numerico   smallint,
  ordem            smallint      NOT NULL,
  CONSTRAINT pk_opcao_checkin PRIMARY KEY (id_opcao_checkin),
  CONSTRAINT uq_opcao_checkin_item  UNIQUE (id_opcao_checkin, id_item_checkin),
  CONSTRAINT uq_opcao_checkin_ordem UNIQUE (id_item_checkin, ordem),
  CONSTRAINT fk_opcao_checkin_item FOREIGN KEY (id_item_checkin)
    REFERENCES item_checkin (id_item_checkin) ON DELETE CASCADE
);

CREATE TABLE checkin (
  id_checkin                  uuid            NOT NULL DEFAULT gen_random_uuid(),
  id_colaborador              uuid            NOT NULL,
  id_ciclo_piloto             uuid            NOT NULL,
  id_empresa                  uuid            NOT NULL,
  data_referencia             date            NOT NULL,
  tipo                        checkin_tipo    NOT NULL,
  enviado_em                  timestamptz(3),
  respondido_em               timestamptz(3),
  status                      checkin_status  NOT NULL DEFAULT 'pendente',
  -- contadores de estado: sustentam a proteção (3.1) e o escalonamento por duração (2.4)
  nivel_atencao               nivel_atencao,
  sondas_disparadas           smallint        NOT NULL DEFAULT 0,
  dias_vermelhos_seguidos     smallint        NOT NULL DEFAULT 0,
  dias_duracao_curta_seguidos smallint        NOT NULL DEFAULT 0,
  rotativa_suspensa           boolean         NOT NULL DEFAULT false,
  motivo_nao_envio            varchar(40),
  CONSTRAINT pk_checkin PRIMARY KEY (id_checkin),
  CONSTRAINT uq_checkin_colaborador_data_tipo
    UNIQUE (id_colaborador, data_referencia, tipo),
  CONSTRAINT fk_checkin_colaborador FOREIGN KEY (id_colaborador, id_empresa)
    REFERENCES colaborador (id_colaborador, id_empresa) ON DELETE CASCADE,
  CONSTRAINT fk_checkin_ciclo FOREIGN KEY (id_ciclo_piloto, id_empresa)
    REFERENCES ciclo_piloto (id_ciclo_piloto, id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_checkin_respondido CHECK (status <> 'respondido'
                                          OR respondido_em IS NOT NULL),
  CONSTRAINT ck_checkin_janela     CHECK (respondido_em IS NULL
                                          OR enviado_em IS NULL
                                          OR respondido_em >= enviado_em),
  CONSTRAINT ck_checkin_sondas     CHECK (sondas_disparadas >= 0),
  CONSTRAINT ck_checkin_motivo     CHECK (motivo_nao_envio IS NULL
                                          OR length(motivo_nao_envio) > 0)
);
CREATE INDEX ix_checkin_ciclo_data_status ON checkin (id_ciclo_piloto, data_referencia, status);
CREATE INDEX ix_checkin_colaborador_status ON checkin (id_colaborador, status, data_referencia);
COMMENT ON COLUMN checkin.dias_vermelhos_seguidos     IS 'executa a regra de proteção da seção 3.1';
COMMENT ON COLUMN checkin.dias_duracao_curta_seguidos IS 'executa o escalonamento por duração da seção 2.4';
COMMENT ON COLUMN checkin.motivo_nao_envio            IS 'por que a rotativa ou a sonda não foi enviada';

CREATE TABLE resposta_checkin (
  id_resposta_checkin uuid           NOT NULL DEFAULT gen_random_uuid(),
  id_checkin          uuid           NOT NULL,
  id_item_checkin     uuid           NOT NULL,
  valor_numero        numeric(8,2),
  valor_hora          time,
  valor_hora2         time,
  valor_texto         varchar(1000),
  id_opcao_checkin    uuid,
  pulado              boolean        NOT NULL DEFAULT false,
  CONSTRAINT pk_resposta_checkin PRIMARY KEY (id_resposta_checkin),
  CONSTRAINT uq_resposta_checkin_item UNIQUE (id_checkin, id_item_checkin),
  CONSTRAINT fk_resposta_checkin_checkin FOREIGN KEY (id_checkin)
    REFERENCES checkin (id_checkin) ON DELETE CASCADE,
  CONSTRAINT fk_resposta_checkin_item FOREIGN KEY (id_item_checkin)
    REFERENCES item_checkin (id_item_checkin) ON DELETE RESTRICT,
  CONSTRAINT fk_resposta_checkin_opcao FOREIGN KEY (id_opcao_checkin, id_item_checkin)
    REFERENCES opcao_checkin (id_opcao_checkin, id_item_checkin) ON DELETE RESTRICT,
  CONSTRAINT ck_resposta_checkin_valor_unico CHECK (
    ((valor_numero     IS NOT NULL)::int +
     (valor_hora       IS NOT NULL)::int +
     (valor_hora2      IS NOT NULL)::int +
     (valor_texto      IS NOT NULL)::int +
     (id_opcao_checkin IS NOT NULL)::int) <= 1),
  -- item pulado não pode carregar valor
  CONSTRAINT ck_resposta_checkin_pulado CHECK (
    NOT pulado
    OR (valor_numero IS NULL AND valor_hora IS NULL AND valor_hora2 IS NULL
        AND valor_texto IS NULL AND id_opcao_checkin IS NULL))
);
CREATE INDEX ix_resposta_checkin_item  ON resposta_checkin (id_item_checkin);
CREATE INDEX ix_resposta_checkin_opcao ON resposta_checkin (id_opcao_checkin, id_item_checkin);

-- ============================================================================
-- 7. SEGURANÇA E CONTEÚDO EDUCATIVO
-- ============================================================================
CREATE TABLE alerta_seguranca (
  id_alerta_seguranca uuid           NOT NULL DEFAULT gen_random_uuid(),
  id_colaborador      uuid           NOT NULL,
  id_ciclo_piloto     uuid           NOT NULL,
  origem              alerta_origem  NOT NULL,
  id_resposta         uuid,
  id_resposta_checkin uuid,
  item_gatilho        varchar(30)    NOT NULL,
  gravidade           gravidade_enum NOT NULL DEFAULT 'MEDIA',
  encaminhamento      varchar(500),
  acionado_em         timestamptz(3) NOT NULL DEFAULT now(),
  CONSTRAINT pk_alerta_seguranca PRIMARY KEY (id_alerta_seguranca),
  CONSTRAINT fk_alerta_seguranca_colaborador FOREIGN KEY (id_colaborador)
    REFERENCES colaborador (id_colaborador) ON DELETE CASCADE,
  CONSTRAINT fk_alerta_seguranca_ciclo FOREIGN KEY (id_ciclo_piloto)
    REFERENCES ciclo_piloto (id_ciclo_piloto) ON DELETE CASCADE,
  CONSTRAINT fk_alerta_seguranca_resposta FOREIGN KEY (id_resposta)
    REFERENCES resposta (id_resposta) ON DELETE CASCADE,
  CONSTRAINT fk_alerta_seguranca_resposta_checkin FOREIGN KEY (id_resposta_checkin)
    REFERENCES resposta_checkin (id_resposta_checkin) ON DELETE CASCADE,
  CONSTRAINT ck_alerta_seguranca_origem CHECK (
    (origem = 'T0'      AND id_resposta IS NOT NULL)
    OR (origem = 'CHECKIN' AND id_resposta_checkin IS NOT NULL))
);
CREATE INDEX ix_alerta_seguranca_ciclo_gravidade ON alerta_seguranca (id_ciclo_piloto, gravidade);
CREATE INDEX ix_alerta_seguranca_colaborador     ON alerta_seguranca (id_colaborador);

CREATE TABLE microconteudo (
  id_microconteudo uuid           NOT NULL DEFAULT gen_random_uuid(),
  tema             varchar(120)   NOT NULL,
  faixa_gatilho    varchar(60)    NOT NULL,
  texto            text           NOT NULL,
  versao           smallint       NOT NULL DEFAULT 1,
  vigente          boolean        NOT NULL DEFAULT true,
  criado_em        timestamptz(3) NOT NULL DEFAULT now(),
  CONSTRAINT pk_microconteudo PRIMARY KEY (id_microconteudo),
  CONSTRAINT uq_microconteudo_tema_faixa_versao UNIQUE (tema, faixa_gatilho, versao)
);

-- ============================================================================
-- 8. ACERVO DE VÍDEOS, EXPERIMENTO, SILÊNCIO E FEEDBACK (especificação v1.1)
-- ============================================================================
CREATE TABLE video_mia (
  id_video_mia  uuid           NOT NULL DEFAULT gen_random_uuid(),
  codigo        varchar(40)    NOT NULL,
  momento       momento_video  NOT NULL,
  nivel_alvo    nivel_atencao,
  dimensao      dimensao_enum,
  tema          varchar(80)    NOT NULL,
  arquivo_path  varchar(500)   NOT NULL,
  duracao_seg   smallint       NOT NULL,
  transcricao   text           NOT NULL,
  versao        smallint       NOT NULL DEFAULT 1,
  vigente       boolean        NOT NULL DEFAULT true,
  criado_em     timestamptz(3) NOT NULL DEFAULT now(),
  CONSTRAINT pk_video_mia        PRIMARY KEY (id_video_mia),
  CONSTRAINT uq_video_codigo_versao UNIQUE (codigo, versao),
  CONSTRAINT ck_video_duracao    CHECK (duracao_seg BETWEEN 15 AND 60),
  CONSTRAINT ck_video_transcricao CHECK (length(trim(transcricao)) > 0)
);
CREATE INDEX ix_video_selecao ON video_mia (momento, nivel_alvo, dimensao, vigente);
COMMENT ON COLUMN video_mia.dimensao    IS 'SONO, ENERGIA, DURACAO (duração curta persistente) ou SEGURANCA';
COMMENT ON COLUMN video_mia.transcricao IS 'obrigatória: versão em texto para leitura no trabalho';

CREATE TABLE conteudo_enviado (
  id_conteudo_enviado uuid           NOT NULL DEFAULT gen_random_uuid(),
  id_checkin          uuid           NOT NULL,
  id_video_mia        uuid,
  tipo_momento        momento_video,
  omitido             boolean        NOT NULL DEFAULT false,
  motivo_omissao      varchar(40),
  enviado_em          timestamptz(3) NOT NULL DEFAULT now(),
  visualizado_em      timestamptz(3),
  CONSTRAINT pk_conteudo_enviado PRIMARY KEY (id_conteudo_enviado),
  CONSTRAINT uq_conteudo_por_checkin UNIQUE (id_checkin),
  CONSTRAINT fk_conteudo_checkin FOREIGN KEY (id_checkin)
    REFERENCES checkin (id_checkin) ON DELETE CASCADE,
  CONSTRAINT fk_conteudo_video FOREIGN KEY (id_video_mia)
    REFERENCES video_mia (id_video_mia) ON DELETE SET NULL,
  -- coerência: ou enviou peça, ou registrou o motivo de não enviar
  CONSTRAINT ck_conteudo_coerente CHECK (
    (omitido AND id_video_mia IS NULL AND tipo_momento IS NULL AND motivo_omissao IS NOT NULL)
    OR (NOT omitido AND id_video_mia IS NOT NULL AND tipo_momento IS NOT NULL))
);
CREATE INDEX ix_conteudo_rotacao ON conteudo_enviado (id_video_mia, enviado_em);
COMMENT ON COLUMN conteudo_enviado.motivo_omissao
  IS 'consolida motivo_omissao e motivo_nao_envio_video da especificação: teto semanal, janela de 21 dias, acervo esgotado';

CREATE TABLE experimento (
  id_experimento      uuid               NOT NULL DEFAULT gen_random_uuid(),
  id_colaborador      uuid               NOT NULL,
  id_ciclo_piloto     uuid               NOT NULL,
  id_empresa          uuid               NOT NULL,
  id_video_mia        uuid,
  codigo_dica         varchar(40)        NOT NULL,
  hipotese            varchar(200)       NOT NULL,
  metrica             metrica_exp        NOT NULL,
  data_proposta       date               NOT NULL,
  data_aceite         date,
  data_inicio         date,
  data_fim_prevista   date,
  status              experimento_status NOT NULL DEFAULT 'PROPOSTO',
  adesao_final        adesao_final,
  media_antes         numeric(6,2),
  media_durante       numeric(6,2),
  delta_metrica       numeric(6,2),
  desfecho            desfecho_exp,
  veredito_pessoal    veredito_pessoal,
  encerrado_em        timestamptz(3),
  CONSTRAINT pk_experimento PRIMARY KEY (id_experimento),
  CONSTRAINT fk_experimento_colaborador FOREIGN KEY (id_colaborador, id_empresa)
    REFERENCES colaborador (id_colaborador, id_empresa) ON DELETE CASCADE,
  CONSTRAINT fk_experimento_ciclo FOREIGN KEY (id_ciclo_piloto, id_empresa)
    REFERENCES ciclo_piloto (id_ciclo_piloto, id_empresa) ON DELETE CASCADE,
  CONSTRAINT fk_experimento_video FOREIGN KEY (id_video_mia)
    REFERENCES video_mia (id_video_mia) ON DELETE SET NULL,
  CONSTRAINT ck_experimento_datas CHECK (
    status NOT IN ('ACEITO','EM_CURSO','PAUSADO') OR data_inicio IS NOT NULL),
  CONSTRAINT ck_experimento_desfecho CHECK (
    (status <> 'ENCERRADO' AND desfecho IS NULL)
    OR (status = 'ENCERRADO' AND desfecho IS NOT NULL)),
  CONSTRAINT ck_experimento_janela CHECK (
    data_fim_prevista IS NULL OR data_inicio IS NULL
    OR data_fim_prevista > data_inicio)
);
CREATE INDEX ix_experimento_colaborador ON experimento (id_colaborador, status);
CREATE INDEX ix_experimento_ciclo       ON experimento (id_ciclo_piloto, status);
-- um experimento ativo por pessoa: índice parcial substitui a coluna gerada
CREATE UNIQUE INDEX uq_experimento_ativo
  ON experimento (id_colaborador)
  WHERE status IN ('ACEITO','EM_CURSO','PAUSADO');

CREATE TABLE silencio (
  id_silencio                uuid            NOT NULL DEFAULT gen_random_uuid(),
  id_colaborador             uuid            NOT NULL,
  id_ciclo_piloto            uuid            NOT NULL,
  id_empresa                 uuid            NOT NULL,
  inicio_em                  date            NOT NULL,
  ultimo_checkin_respondido  date,
  dias_sem_resposta          smallint        NOT NULL DEFAULT 0,
  estagio                    silencio_estagio NOT NULL DEFAULT 'LACUNA',
  motivo_pedido_em           timestamptz(3),
  motivo                     motivo_silencio,
  motivo_em                  timestamptz(3),
  ajuste_aplicado            ajuste_enum,
  ajuste_ate                 date,
  retomada_em                date,
  criado_em                  timestamptz(3)  NOT NULL DEFAULT now(),
  CONSTRAINT pk_silencio PRIMARY KEY (id_silencio),
  CONSTRAINT uq_silencio_ativo UNIQUE (id_colaborador, id_ciclo_piloto, inicio_em),
  CONSTRAINT fk_silencio_colaborador FOREIGN KEY (id_colaborador, id_empresa)
    REFERENCES colaborador (id_colaborador, id_empresa) ON DELETE CASCADE,
  CONSTRAINT fk_silencio_ciclo FOREIGN KEY (id_ciclo_piloto, id_empresa)
    REFERENCES ciclo_piloto (id_ciclo_piloto, id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_silencio_motivo CHECK (motivo IS NULL OR motivo_em IS NOT NULL),
  CONSTRAINT ck_silencio_dias   CHECK (dias_sem_resposta >= 0)
);
CREATE INDEX ix_silencio_estagio ON silencio (id_ciclo_piloto, estagio);
COMMENT ON COLUMN silencio.motivo_pedido_em
  IS 'garante o convite único: registra que a pergunta foi feita, mesmo sem resposta';

CREATE TABLE feedback_qualitativo (
  id_feedback           uuid             NOT NULL DEFAULT gen_random_uuid(),
  id_colaborador        uuid             NOT NULL,
  id_ciclo_piloto       uuid             NOT NULL,
  id_empresa            uuid             NOT NULL,
  marco                 feedback_marco   NOT NULL,
  data_referencia       date             NOT NULL,
  dias_respondidos      smallint         NOT NULL,
  dias_no_periodo       smallint         NOT NULL,
  regularidade          regularidade_enum,
  direcao               direcao_enum,
  padrao_dominante      padrao_enum,
  experimentos_total    smallint,
  experimentos_validos  smallint,
  itens_manter          text,
  ficou_em_aberto       varchar(30),
  encaminhamento_seguranca boolean      NOT NULL DEFAULT false,
  versao_reduzida       boolean          NOT NULL DEFAULT false,
  texto_gerado          text             NOT NULL,
  versao_frases         varchar(20)      NOT NULL,
  enviado_em            timestamptz(3),
  visualizado_em        timestamptz(3),
  feed_opt_out          boolean          NOT NULL DEFAULT false,
  CONSTRAINT pk_feedback_qualitativo PRIMARY KEY (id_feedback),
  CONSTRAINT uq_feedback_marco UNIQUE (id_colaborador, id_ciclo_piloto, marco),
  CONSTRAINT fk_feedback_colaborador FOREIGN KEY (id_colaborador, id_empresa)
    REFERENCES colaborador (id_colaborador, id_empresa) ON DELETE CASCADE,
  CONSTRAINT fk_feedback_ciclo FOREIGN KEY (id_ciclo_piloto, id_empresa)
    REFERENCES ciclo_piloto (id_ciclo_piloto, id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_feedback_cobertura CHECK (dias_respondidos <= dias_no_periodo),
  CONSTRAINT ck_feedback_texto     CHECK (length(trim(texto_gerado)) > 0)
);
CREATE INDEX ix_feedback_envio ON feedback_qualitativo (id_ciclo_piloto, enviado_em);
COMMENT ON COLUMN feedback_qualitativo.texto_gerado
  IS 'registro do que a pessoa leu; permite reconstituição e auditoria';

CREATE TABLE feedback_snapshot (
  id_feedback_snapshot  uuid           NOT NULL DEFAULT gen_random_uuid(),
  id_colaborador        uuid           NOT NULL,
  id_ciclo_piloto       uuid           NOT NULL,
  marco                 snapshot_marco NOT NULL,
  sono_medio            numeric(4,2)   NOT NULL,
  energia_media         numeric(4,2)   NOT NULL,
  duracao_mediana_faixa smallint       NOT NULL,
  padrao_dominante      padrao_enum,
  criado_em             timestamptz(3) NOT NULL DEFAULT now(),
  CONSTRAINT pk_feedback_snapshot PRIMARY KEY (id_feedback_snapshot),
  CONSTRAINT uq_snapshot_marco UNIQUE (id_colaborador, id_ciclo_piloto, marco),
  CONSTRAINT fk_snapshot_colaborador FOREIGN KEY (id_colaborador)
    REFERENCES colaborador (id_colaborador) ON DELETE CASCADE,
  CONSTRAINT ck_snapshot_faixa CHECK (duracao_mediana_faixa BETWEEN 1 AND 4)
);
COMMENT ON TABLE feedback_snapshot
  IS 'números que serviram de base ao marco; indispensável porque os registros brutos podem ter sido anonimizados';

-- ============================================================================
-- 9. PAINEL AGREGADO
-- ============================================================================
CREATE TABLE indicador_agregado (
  id_indicador_agregado uuid           NOT NULL DEFAULT gen_random_uuid(),
  id_empresa            uuid           NOT NULL,
  id_ciclo_piloto       uuid           NOT NULL,
  periodo               periodo_enum   NOT NULL,
  referencia            date           NOT NULL,
  metrica               varchar(80)    NOT NULL,
  valor                 numeric(12,4)  NOT NULL,
  n_respondentes        integer        NOT NULL,
  calculado_em          timestamptz(3) NOT NULL DEFAULT now(),
  CONSTRAINT pk_indicador_agregado PRIMARY KEY (id_indicador_agregado),
  CONSTRAINT uq_indicador_agregado UNIQUE (id_ciclo_piloto, periodo, referencia, metrica),
  CONSTRAINT fk_indicador_agregado_empresa FOREIGN KEY (id_empresa)
    REFERENCES empresa (id_empresa) ON DELETE CASCADE,
  CONSTRAINT fk_indicador_agregado_ciclo FOREIGN KEY (id_ciclo_piloto)
    REFERENCES ciclo_piloto (id_ciclo_piloto) ON DELETE CASCADE,
  -- k-anonimato alinhado ao termo de consentimento (regra n < 10)
  CONSTRAINT ck_indicador_agregado_n CHECK (n_respondentes >= 10)
);
CREATE INDEX ix_indicador_agregado_ciclo ON indicador_agregado (id_ciclo_piloto, periodo, referencia);
COMMENT ON CONSTRAINT ck_indicador_agregado_n ON indicador_agregado
  IS 'o MySQL aceitava 5; o termo exige 10. Pendência 2 da especificação v1.1, resolvida pelo valor mais restritivo';