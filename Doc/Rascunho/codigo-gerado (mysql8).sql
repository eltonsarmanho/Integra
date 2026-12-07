-- ============================================================================
-- PROGRAMA INTEGRA — Fase 1: Sono
-- Modelo de dados relacional + carga do catálogo T0
-- MySQL 8.0.16+ | Convenção: PK = id_<tabela> | FK = id_<tabela_referenciada>
-- Todo DATETIME(3) é gravado em UTC
-- ============================================================================

SET NAMES utf8mb4;
SET time_zone = '+00:00';

-- ----------------------------------------------------------------------------
-- 1. CADASTRO DA EMPRESA
-- ----------------------------------------------------------------------------
CREATE TABLE empresa (
  id_empresa          CHAR(36)        NOT NULL DEFAULT (UUID()),
  cnpj                CHAR(14)        NOT NULL,
  razao_social        VARCHAR(200)    NOT NULL,
  nome_fantasia       VARCHAR(200)    NULL,
  cnae_principal      VARCHAR(10)     NULL,
  setor               VARCHAR(120)    NULL,
  porte               ENUM('MEI','ME','EPP','Medio','Grande') NULL,
  site                VARCHAR(255)    NULL,
  telefone_e164       VARCHAR(20)     NULL,
  endereco            VARCHAR(400)    NULL,
  total_colaboradores INT UNSIGNED    NOT NULL,
  inicio_previsto     DATE            NULL,
  duracao_dias        SMALLINT UNSIGNED NOT NULL DEFAULT 90,
  status              ENUM('prospect','onboarding','ativo','suspenso','encerrado')
                                      NOT NULL DEFAULT 'onboarding',
  criado_em           DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  atualizado_em       DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3)
                                      ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (id_empresa),
  UNIQUE KEY uq_empresa_cnpj (cnpj),
  CONSTRAINT ck_empresa_cnpj    CHECK (cnpj REGEXP '^[0-9]{14}$'),
  CONSTRAINT ck_empresa_total   CHECK (total_colaboradores >= 1),
  CONSTRAINT ck_empresa_duracao CHECK (duracao_dias > 0),
  CONSTRAINT ck_empresa_tel     CHECK (telefone_e164 IS NULL
                                       OR telefone_e164 REGEXP '^\\+[1-9][0-9]{10,14}$'),
  CONSTRAINT ck_empresa_site    CHECK (site IS NULL OR site REGEXP '^https?://')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE logo_empresa (
  id_logo_empresa CHAR(36)          NOT NULL DEFAULT (UUID()),
  id_empresa      CHAR(36)          NOT NULL,
  storage_path    VARCHAR(500)      NOT NULL,
  mime_type       VARCHAR(100)      NOT NULL DEFAULT 'image/png',
  largura_px      SMALLINT UNSIGNED NOT NULL,
  altura_px       SMALLINT UNSIGNED NOT NULL,
  sha256          CHAR(64)          NOT NULL,
  validada        TINYINT(1)        NOT NULL DEFAULT 0,
  criado_em       DATETIME(3)       NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (id_logo_empresa),
  UNIQUE KEY uq_logo_empresa_id_empresa (id_empresa),
  CONSTRAINT fk_logo_empresa_id_empresa FOREIGN KEY (id_empresa)
    REFERENCES empresa(id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_logo_quadrada  CHECK (largura_px = altura_px),
  CONSTRAINT ck_logo_resolucao CHECK (largura_px >= 512),
  CONSTRAINT ck_logo_png       CHECK (mime_type = 'image/png'),
  CONSTRAINT ck_logo_sha       CHECK (sha256 REGEXP '^[0-9a-f]{64}$')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE setor_empresa (
  id_setor_empresa  CHAR(36)          NOT NULL DEFAULT (UUID()),
  id_empresa        CHAR(36)          NOT NULL,
  nome              VARCHAR(120)      NOT NULL,
  qtd_colaboradores INT UNSIGNED      NOT NULL DEFAULT 0,
  criado_em         DATETIME(3)       NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (id_setor_empresa),
  UNIQUE KEY uq_setor_empresa_nome (id_empresa, nome),
  KEY ix_setor_empresa_id_empresa (id_empresa),
  CONSTRAINT fk_setor_empresa_id_empresa FOREIGN KEY (id_empresa)
    REFERENCES empresa(id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_setor_empresa_qtd CHECK (qtd_colaboradores >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE contato_empresa (
  id_contato_empresa CHAR(36)      NOT NULL DEFAULT (UUID()),
  id_empresa         CHAR(36)      NOT NULL,
  papel              ENUM('RESPONSAVEL_PILOTO','DPO') NOT NULL,
  nome               VARCHAR(200)  NOT NULL,
  cargo              VARCHAR(120)  NULL,
  email              VARCHAR(255)  NOT NULL,
  telefone_e164      VARCHAR(20)   NULL,
  criado_em          DATETIME(3)   NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (id_contato_empresa),
  UNIQUE KEY uq_contato_empresa_papel (id_empresa, papel),
  KEY ix_contato_empresa_id_empresa (id_empresa),
  CONSTRAINT fk_contato_empresa_id_empresa FOREIGN KEY (id_empresa)
    REFERENCES empresa(id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_contato_empresa_email CHECK (email REGEXP '^[^@[:space:]]+@[^@[:space:]]+\\.[^@[:space:]]{2,}$'),
  CONSTRAINT ck_contato_empresa_tel   CHECK (telefone_e164 IS NULL
                                             OR telefone_e164 REGEXP '^\\+[1-9][0-9]{10,14}$')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE aceite_lgpd (
  id_aceite_lgpd CHAR(36)     NOT NULL DEFAULT (UUID()),
  id_empresa     CHAR(36)     NOT NULL,
  tipo           ENUM('TRATAMENTO_DADOS','USO_MARCA','COMUNICACAO_COLABORADORES',
                      'TERMO_PARTICIPACAO','CONTATO_WHATSAPP') NOT NULL,
  versao_termo   VARCHAR(30)  NOT NULL,
  aceito_em      DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  ip_origem      VARCHAR(45)  NULL,
  user_agent     VARCHAR(400) NULL,
  PRIMARY KEY (id_aceite_lgpd),
  UNIQUE KEY uq_aceite_lgpd_empresa_tipo_versao (id_empresa, tipo, versao_termo),
  KEY ix_aceite_lgpd_id_empresa (id_empresa),
  CONSTRAINT fk_aceite_lgpd_id_empresa FOREIGN KEY (id_empresa)
    REFERENCES empresa(id_empresa) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE config_piloto (
  id_empresa              CHAR(36)     NOT NULL,
  tem_programa_bemestar   TINYINT(1)   NOT NULL DEFAULT 0,
  programa_bemestar_nome  VARCHAR(200) NULL,
  restricao_whatsapp      TINYINT(1)   NOT NULL DEFAULT 0,
  restricao_whatsapp_desc VARCHAR(500) NULL,
  criado_em               DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (id_empresa),
  CONSTRAINT fk_config_piloto_id_empresa FOREIGN KEY (id_empresa)
    REFERENCES empresa(id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_config_piloto_programa CHECK (tem_programa_bemestar = 0
                                              OR programa_bemestar_nome IS NOT NULL),
  CONSTRAINT ck_config_piloto_whats    CHECK (restricao_whatsapp = 0
                                              OR restricao_whatsapp_desc IS NOT NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE config_piloto_canal (
  id_empresa CHAR(36) NOT NULL,
  canal      ENUM('EMAIL','MURAL','INTRANET','WHATSAPP','OUTRO') NOT NULL,
  PRIMARY KEY (id_empresa, canal),
  CONSTRAINT fk_config_piloto_canal_id_empresa FOREIGN KEY (id_empresa)
    REFERENCES empresa(id_empresa) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ----------------------------------------------------------------------------
-- 2. CICLO DO PILOTO
-- ----------------------------------------------------------------------------
CREATE TABLE ciclo_piloto (
  id_ciclo_piloto CHAR(36)          NOT NULL DEFAULT (UUID()),
  id_empresa      CHAR(36)          NOT NULL,
  codigo          VARCHAR(40)       NOT NULL,
  fase            VARCHAR(40)       NOT NULL DEFAULT 'SONO',
  inicio          DATE              NOT NULL,
  duracao_dias    SMALLINT UNSIGNED NOT NULL DEFAULT 90,
  status          ENUM('planejado','ativo','encerrado','cancelado')
                                    NOT NULL DEFAULT 'planejado',
  criado_em       DATETIME(3)       NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (id_ciclo_piloto),
  UNIQUE KEY uq_ciclo_piloto_codigo  (id_empresa, codigo),
  UNIQUE KEY uq_ciclo_piloto_tenant  (id_ciclo_piloto, id_empresa),
  KEY ix_ciclo_piloto_empresa_status (id_empresa, status),
  CONSTRAINT fk_ciclo_piloto_id_empresa FOREIGN KEY (id_empresa)
    REFERENCES empresa(id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_ciclo_piloto_duracao CHECK (duracao_dias > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ----------------------------------------------------------------------------
-- 3. PARTICIPANTE
-- ----------------------------------------------------------------------------
CREATE TABLE colaborador (
  id_colaborador CHAR(36)     NOT NULL DEFAULT (UUID()),
  id_empresa     CHAR(36)     NOT NULL,
  cpf_hash       CHAR(64)     NOT NULL,
  telefone_e164  VARCHAR(20)  NOT NULL,
  status         ENUM('ativo','afastado','desligado','anonimizado')
                              NOT NULL DEFAULT 'ativo',
  criado_em      DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (id_colaborador),
  UNIQUE KEY uq_colaborador_tenant   (id_colaborador, id_empresa),
  UNIQUE KEY uq_colaborador_cpf      (cpf_hash),
  UNIQUE KEY uq_colaborador_telefone (telefone_e164),
  KEY ix_colaborador_empresa_status  (id_empresa, status),
  CONSTRAINT fk_colaborador_id_empresa FOREIGN KEY (id_empresa)
    REFERENCES empresa(id_empresa) ON DELETE RESTRICT,
  CONSTRAINT ck_colaborador_cpf CHECK (cpf_hash REGEXP '^[0-9a-f]{64}$'),
  CONSTRAINT ck_colaborador_tel CHECK (telefone_e164 REGEXP '^\\+[1-9][0-9]{10,14}$')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE colaborador_horario_pref (
  id_colaborador CHAR(36) NOT NULL,
  horario        ENUM('MANHA','TARDE','NOITE','INDIFERENTE') NOT NULL,
  PRIMARY KEY (id_colaborador, horario),
  CONSTRAINT fk_colaborador_horario_pref_id_colaborador
    FOREIGN KEY (id_colaborador) REFERENCES colaborador(id_colaborador) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE identificacao_pii (
  id_colaborador   CHAR(36)       NOT NULL,
  nome_exibicao    VARCHAR(200)   NOT NULL,
  cpf_cifrado      VARBINARY(255) NOT NULL,
  telefone_cifrado VARBINARY(255) NOT NULL,
  email_cifrado    VARBINARY(255) NULL,
  criado_em        DATETIME(3)    NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  atualizado_em    DATETIME(3)    NOT NULL DEFAULT CURRENT_TIMESTAMP(3)
                                  ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (id_colaborador),
  CONSTRAINT fk_identificacao_pii_id_colaborador FOREIGN KEY (id_colaborador)
    REFERENCES colaborador(id_colaborador) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE consentimento (
  id_consentimento CHAR(36)     NOT NULL DEFAULT (UUID()),
  id_colaborador   CHAR(36)     NOT NULL,
  termo            ENUM('TERMO_PARTICIPACAO','CONTATO_WHATSAPP') NOT NULL,
  versao_termo     VARCHAR(30)  NOT NULL,
  concedido        TINYINT(1)   NOT NULL,
  registrado_em    DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  revogado_em      DATETIME(3)  NULL,
  PRIMARY KEY (id_consentimento),
  UNIQUE KEY uq_consentimento_colaborador_termo_versao
    (id_colaborador, termo, versao_termo),
  KEY ix_consentimento_id_colaborador (id_colaborador),
  CONSTRAINT fk_consentimento_id_colaborador FOREIGN KEY (id_colaborador)
    REFERENCES colaborador(id_colaborador) ON DELETE CASCADE,
  CONSTRAINT ck_consentimento_revogacao CHECK (
    revogado_em IS NULL OR revogado_em >= registrado_em)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE colaborador_ciclo (
  id_colaborador_ciclo CHAR(36) NOT NULL DEFAULT (UUID()),
  id_colaborador       CHAR(36) NOT NULL,
  id_ciclo_piloto      CHAR(36) NOT NULL,
  id_empresa           CHAR(36) NOT NULL,
  id_setor_empresa     CHAR(36) NULL,
  matriculado_em       DATE     NOT NULL,
  desligado_em         DATE     NULL,
  PRIMARY KEY (id_colaborador_ciclo),
  UNIQUE KEY uq_colaborador_ciclo (id_colaborador, id_ciclo_piloto),
  KEY ix_colaborador_ciclo_ciclo_setor (id_ciclo_piloto, id_setor_empresa),
  KEY ix_colaborador_ciclo_setor (id_setor_empresa),
  CONSTRAINT fk_colaborador_ciclo_colaborador
    FOREIGN KEY (id_colaborador, id_empresa)
    REFERENCES colaborador(id_colaborador, id_empresa) ON DELETE CASCADE,
  CONSTRAINT fk_colaborador_ciclo_ciclo
    FOREIGN KEY (id_ciclo_piloto, id_empresa)
    REFERENCES ciclo_piloto(id_ciclo_piloto, id_empresa) ON DELETE CASCADE,
  CONSTRAINT fk_colaborador_ciclo_setor
    FOREIGN KEY (id_setor_empresa)
    REFERENCES setor_empresa(id_setor_empresa) ON DELETE SET NULL,
  CONSTRAINT ck_colaborador_ciclo_datas CHECK (desligado_em IS NULL
                                               OR desligado_em >= matriculado_em)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ----------------------------------------------------------------------------
-- 4. CATÁLOGO DE PERGUNTAS
-- ----------------------------------------------------------------------------
CREATE TABLE pergunta (
  id_pergunta       CHAR(36)     NOT NULL DEFAULT (UUID()),
  instrumento       VARCHAR(20)  NOT NULL DEFAULT 'T0',
  codigo            VARCHAR(15)  NOT NULL,
  etapa             TINYINT UNSIGNED NOT NULL,
  secao             VARCHAR(60)  NULL COMMENT 'subtítulo interno exibido antes do bloco',
  ordem             SMALLINT UNSIGNED NOT NULL COMMENT 'posição de exibição',
  texto             VARCHAR(500) NOT NULL,
  tipo              ENUM('NUMERO','HORA','HORA2','TEXTO','BOOLEANO','RADIO','MULTI','LISTA')
                                 NOT NULL,
  obrigatoria       TINYINT(1)   NOT NULL DEFAULT 1,
  ajuda             VARCHAR(500) NULL,
  nota              VARCHAR(500) NULL,
  condicional_de    VARCHAR(15)  NULL,
  condicional_valor VARCHAR(100) NULL,
  ativo             TINYINT(1)   NOT NULL DEFAULT 1,
  vigencia_inicio   DATE         NOT NULL,
  vigencia_fim      DATE         NULL,
  codigo_vigente    VARCHAR(15)
    GENERATED ALWAYS AS (IF(vigencia_fim IS NULL, codigo, NULL)) STORED,
  PRIMARY KEY (id_pergunta),
  UNIQUE KEY uq_pergunta_codigo  (instrumento, codigo, vigencia_inicio),
  UNIQUE KEY uq_pergunta_vigente (instrumento, codigo_vigente),
  KEY ix_pergunta_busca  (instrumento, etapa, ordem, ativo),
  KEY ix_pergunta_secao  (instrumento, etapa, secao),
  CONSTRAINT ck_pergunta_etapa    CHECK (etapa BETWEEN 1 AND 10),
  CONSTRAINT ck_pergunta_ordem    CHECK (ordem > 0),
  CONSTRAINT ck_pergunta_vigencia CHECK (vigencia_fim IS NULL
                                         OR vigencia_fim > vigencia_inicio)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE opcao_resposta (
  id_opcao_resposta CHAR(36)          NOT NULL DEFAULT (UUID()),
  id_pergunta       CHAR(36)          NOT NULL,
  rotulo            VARCHAR(200)      NOT NULL,
  valor_numerico    DECIMAL(6,2)      NULL,
  ordem             SMALLINT UNSIGNED NOT NULL,
  exclusiva         TINYINT(1)        NOT NULL DEFAULT 0,
  PRIMARY KEY (id_opcao_resposta),
  UNIQUE KEY uq_opcao_resposta_pergunta (id_opcao_resposta, id_pergunta),
  UNIQUE KEY uq_opcao_resposta_ordem    (id_pergunta, ordem),
  UNIQUE KEY uq_opcao_resposta_rotulo   (id_pergunta, rotulo),
  CONSTRAINT fk_opcao_resposta_id_pergunta FOREIGN KEY (id_pergunta)
    REFERENCES pergunta(id_pergunta) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ----------------------------------------------------------------------------
-- 5. AVALIAÇÕES (T0 / T1 / T2)
-- ----------------------------------------------------------------------------
CREATE TABLE avaliacao (
  id_avaliacao       CHAR(36)          NOT NULL DEFAULT (UUID()),
  id_colaborador     CHAR(36)          NOT NULL,
  id_ciclo_piloto    CHAR(36)          NOT NULL,
  id_empresa         CHAR(36)          NOT NULL,
  tipo               ENUM('T0','T1','T2') NOT NULL,
  status             ENUM('em_andamento','concluida','abandonada')
                                       NOT NULL DEFAULT 'em_andamento',
  iniciada_em        DATETIME(3)       NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  concluida_em       DATETIME(3)       NULL,
  epworth_total      TINYINT UNSIGNED  NULL,
  modulos_concluidos TINYINT UNSIGNED  NOT NULL DEFAULT 0,
  PRIMARY KEY (id_avaliacao),
  UNIQUE KEY uq_avaliacao_colaborador_ciclo_tipo
    (id_colaborador, id_ciclo_piloto, tipo),
  KEY ix_avaliacao_ciclo_tipo_status (id_ciclo_piloto, tipo, status),
  KEY ix_avaliacao_colaborador_tipo  (id_colaborador, tipo),
  CONSTRAINT fk_avaliacao_colaborador
    FOREIGN KEY (id_colaborador, id_empresa)
    REFERENCES colaborador(id_colaborador, id_empresa) ON DELETE CASCADE,
  CONSTRAINT fk_avaliacao_ciclo
    FOREIGN KEY (id_ciclo_piloto, id_empresa)
    REFERENCES ciclo_piloto(id_ciclo_piloto, id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_avaliacao_epworth   CHECK (epworth_total IS NULL
                                           OR epworth_total BETWEEN 0 AND 24),
  CONSTRAINT ck_avaliacao_modulos   CHECK (modulos_concluidos BETWEEN 0 AND 5),
  CONSTRAINT ck_avaliacao_conclusao CHECK (status <> 'concluida'
                                           OR concluida_em IS NOT NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE resposta (
  id_resposta     CHAR(36)      NOT NULL DEFAULT (UUID()),
  id_avaliacao    CHAR(36)      NOT NULL,
  id_pergunta     CHAR(36)      NOT NULL,
  valor_numero    DECIMAL(8,2)  NULL,
  valor_hora      TIME          NULL,
  valor_hora2     TIME          NULL,
  valor_texto     VARCHAR(1000) NULL,
  valor_booleano  TINYINT(1)    NULL,
  respondido_em   DATETIME(3)   NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (id_resposta),
  UNIQUE KEY uq_resposta_avaliacao_pergunta (id_avaliacao, id_pergunta),
  UNIQUE KEY uq_resposta_id_pergunta        (id_resposta, id_pergunta),
  KEY ix_resposta_id_pergunta (id_pergunta),
  CONSTRAINT fk_resposta_id_avaliacao FOREIGN KEY (id_avaliacao)
    REFERENCES avaliacao(id_avaliacao) ON DELETE CASCADE,
  CONSTRAINT fk_resposta_id_pergunta FOREIGN KEY (id_pergunta)
    REFERENCES pergunta(id_pergunta) ON DELETE RESTRICT,
  -- par de horas (HORA2) conta como um único valor preenchido
  CONSTRAINT ck_resposta_valor_unico CHECK (
    (valor_numero IS NOT NULL)
  + (valor_texto IS NOT NULL)
  + (valor_booleano IS NOT NULL)
  + (valor_hora IS NOT NULL OR valor_hora2 IS NOT NULL) <= 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE resposta_opcao (
  id_resposta       CHAR(36) NOT NULL,
  id_opcao_resposta CHAR(36) NOT NULL,
  id_pergunta       CHAR(36) NOT NULL,
  PRIMARY KEY (id_resposta, id_opcao_resposta),
  KEY ix_resposta_opcao_opcao_pergunta (id_opcao_resposta, id_pergunta),
  CONSTRAINT fk_resposta_opcao_resposta FOREIGN KEY (id_resposta, id_pergunta)
    REFERENCES resposta(id_resposta, id_pergunta) ON DELETE CASCADE,
  CONSTRAINT fk_resposta_opcao_opcao FOREIGN KEY (id_opcao_resposta, id_pergunta)
    REFERENCES opcao_resposta(id_opcao_resposta, id_pergunta) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ----------------------------------------------------------------------------
-- 6. CHECK-INS DIÁRIOS
-- ----------------------------------------------------------------------------
CREATE TABLE item_checkin (
  id_item_checkin  CHAR(36)     NOT NULL DEFAULT (UUID()),
  codigo           VARCHAR(30)  NOT NULL,
  texto            VARCHAR(500) NOT NULL,
  tipo             ENUM('NUMERO','HORA','HORA2','TEXTO','BOOLEANO','RADIO','MULTI','LISTA')
                                NOT NULL,
  cadencia         ENUM('DIARIO_FIXO','ROTATIVO_DIA_SEMANA','SEMANAL','MENSAL')
                                NOT NULL,
  dia_semana       TINYINT UNSIGNED NULL COMMENT '0=domingo..6=sábado',
  ordem            SMALLINT UNSIGNED NOT NULL,
  obrigatorio      TINYINT(1)   NOT NULL DEFAULT 1,
  ativo            TINYINT(1)   NOT NULL DEFAULT 1,
  id_pergunta      CHAR(36)     NULL COMMENT 'rastreabilidade ao item do T0',
  PRIMARY KEY (id_item_checkin),
  UNIQUE KEY uq_item_checkin_codigo (codigo),
  KEY ix_item_checkin_cadencia (cadencia, dia_semana, ordem, ativo),
  CONSTRAINT fk_item_checkin_id_pergunta FOREIGN KEY (id_pergunta)
    REFERENCES pergunta(id_pergunta) ON DELETE SET NULL,
  CONSTRAINT ck_item_checkin_dia CHECK (
    (cadencia = 'ROTATIVO_DIA_SEMANA' AND dia_semana BETWEEN 0 AND 6)
    OR (cadencia <> 'ROTATIVO_DIA_SEMANA' AND dia_semana IS NULL))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE opcao_checkin (
  id_opcao_checkin CHAR(36)          NOT NULL DEFAULT (UUID()),
  id_item_checkin  CHAR(36)          NOT NULL,
  rotulo           VARCHAR(200)      NOT NULL,
  valor_numerico   SMALLINT          NULL,
  ordem            SMALLINT UNSIGNED NOT NULL,
  PRIMARY KEY (id_opcao_checkin),
  UNIQUE KEY uq_opcao_checkin_item (id_opcao_checkin, id_item_checkin),
  UNIQUE KEY uq_opcao_checkin_ordem (id_item_checkin, ordem),
  CONSTRAINT fk_opcao_checkin_id_item FOREIGN KEY (id_item_checkin)
    REFERENCES item_checkin(id_item_checkin) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE checkin (
  id_checkin      CHAR(36)     NOT NULL DEFAULT (UUID()),
  id_colaborador  CHAR(36)     NOT NULL,
  id_ciclo_piloto CHAR(36)     NOT NULL,
  id_empresa      CHAR(36)     NOT NULL,
  data_referencia DATE         NOT NULL,
  tipo            ENUM('DIARIO','ROTATIVO','SEMANAL','MENSAL') NOT NULL,
  enviado_em      DATETIME(3)  NULL,
  respondido_em   DATETIME(3)  NULL,
  status          ENUM('pendente','respondido','pulado','expirado')
                               NOT NULL DEFAULT 'pendente',
  PRIMARY KEY (id_checkin),
  UNIQUE KEY uq_checkin_colaborador_data_tipo
    (id_colaborador, data_referencia, tipo),
  KEY ix_checkin_ciclo_data_status (id_ciclo_piloto, data_referencia, status),
  KEY ix_checkin_colaborador_status (id_colaborador, status, data_referencia),
  CONSTRAINT fk_checkin_colaborador
    FOREIGN KEY (id_colaborador, id_empresa)
    REFERENCES colaborador(id_colaborador, id_empresa) ON DELETE CASCADE,
  CONSTRAINT fk_checkin_ciclo
    FOREIGN KEY (id_ciclo_piloto, id_empresa)
    REFERENCES ciclo_piloto(id_ciclo_piloto, id_empresa) ON DELETE CASCADE,
  CONSTRAINT ck_checkin_respondido CHECK (status <> 'respondido'
                                          OR respondido_em IS NOT NULL),
  CONSTRAINT ck_checkin_janela     CHECK (respondido_em IS NULL
                                          OR enviado_em IS NULL
                                          OR respondido_em >= enviado_em)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE resposta_checkin (
  id_resposta_checkin CHAR(36)      NOT NULL DEFAULT (UUID()),
  id_checkin          CHAR(36)      NOT NULL,
  id_item_checkin     CHAR(36)      NOT NULL,
  valor_numero        DECIMAL(8,2)  NULL,
  valor_hora          TIME          NULL,
  valor_hora2         TIME          NULL,
  valor_texto         VARCHAR(1000) NULL,
  id_opcao_checkin    CHAR(36)      NULL,
  PRIMARY KEY (id_resposta_checkin),
  UNIQUE KEY uq_resposta_checkin_item (id_checkin, id_item_checkin),
  KEY ix_resposta_checkin_item  (id_item_checkin),
  KEY ix_resposta_checkin_opcao (id_opcao_checkin, id_item_checkin),
  CONSTRAINT fk_resposta_checkin_checkin FOREIGN KEY (id_checkin)
    REFERENCES checkin(id_checkin) ON DELETE CASCADE,
  CONSTRAINT fk_resposta_checkin_item FOREIGN KEY (id_item_checkin)
    REFERENCES item_checkin(id_item_checkin) ON DELETE RESTRICT,
  CONSTRAINT fk_resposta_checkin_opcao FOREIGN KEY (id_opcao_checkin, id_item_checkin)
    REFERENCES opcao_checkin(id_opcao_checkin, id_item_checkin) ON DELETE RESTRICT,
  CONSTRAINT ck_resposta_checkin_valor_unico CHECK (
    (valor_numero IS NOT NULL)
  + (valor_texto  IS NOT NULL)
  + (id_opcao_checkin IS NOT NULL)
  + (valor_hora IS NOT NULL OR valor_hora2 IS NOT NULL) <= 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ----------------------------------------------------------------------------
-- 7. SEGURANÇA E CONTEÚDO EDUCATIVO
-- ----------------------------------------------------------------------------
CREATE TABLE alerta_seguranca (
  id_alerta_seguranca CHAR(36)     NOT NULL DEFAULT (UUID()),
  id_colaborador      CHAR(36)     NOT NULL,
  id_ciclo_piloto     CHAR(36)     NOT NULL,
  origem              ENUM('T0','CHECKIN') NOT NULL,
  id_resposta         CHAR(36)     NULL,
  id_resposta_checkin CHAR(36)     NULL,
  item_gatilho        VARCHAR(30)  NOT NULL,
  gravidade           ENUM('BAIXA','MEDIA','ALTA') NOT NULL DEFAULT 'MEDIA',
  encaminhamento      VARCHAR(500) NULL,
  acionado_em         DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (id_alerta_seguranca),
  KEY ix_alerta_seguranca_ciclo_gravidade (id_ciclo_piloto, gravidade),
  KEY ix_alerta_seguranca_colaborador (id_colaborador),
  CONSTRAINT fk_alerta_seguranca_colaborador FOREIGN KEY (id_colaborador)
    REFERENCES colaborador(id_colaborador) ON DELETE CASCADE,
  CONSTRAINT fk_alerta_seguranca_ciclo FOREIGN KEY (id_ciclo_piloto)
    REFERENCES ciclo_piloto(id_ciclo_piloto) ON DELETE CASCADE,
  CONSTRAINT fk_alerta_seguranca_resposta FOREIGN KEY (id_resposta)
    REFERENCES resposta(id_resposta) ON DELETE CASCADE,
  CONSTRAINT fk_alerta_seguranca_resposta_checkin FOREIGN KEY (id_resposta_checkin)
    REFERENCES resposta_checkin(id_resposta_checkin) ON DELETE CASCADE,
  CONSTRAINT ck_alerta_seguranca_origem CHECK (
    (origem = 'T0'      AND id_resposta IS NOT NULL)
    OR (origem = 'CHECKIN' AND id_resposta_checkin IS NOT NULL))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE microconteudo (
  id_microconteudo CHAR(36)     NOT NULL DEFAULT (UUID()),
  tema             VARCHAR(120) NOT NULL,
  faixa_gatilho    VARCHAR(60)  NOT NULL,
  texto            TEXT         NOT NULL,
  versao           SMALLINT UNSIGNED NOT NULL DEFAULT 1,
  vigente          TINYINT(1)   NOT NULL DEFAULT 1,
  criado_em        DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (id_microconteudo),
  UNIQUE KEY uq_microconteudo_tema_faixa_versao (tema, faixa_gatilho, versao)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ----------------------------------------------------------------------------
-- 8. PAINEL AGREGADO
-- ----------------------------------------------------------------------------
CREATE TABLE indicador_agregado (
  id_indicador_agregado CHAR(36)          NOT NULL DEFAULT (UUID()),
  id_empresa            CHAR(36)          NOT NULL,
  id_ciclo_piloto       CHAR(36)          NOT NULL,
  periodo               ENUM('DIA','SEMANA','MES','CICLO') NOT NULL,
  referencia            DATE              NOT NULL,
  metrica               VARCHAR(80)       NOT NULL,
  valor                 DECIMAL(12,4)     NOT NULL,
  n_respondentes        INT UNSIGNED      NOT NULL,
  calculado_em          DATETIME(3)       NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (id_indicador_agregado),
  UNIQUE KEY uq_indicador_agregado (id_ciclo_piloto, periodo, referencia, metrica),
  KEY ix_indicador_agregado_ciclo (id_ciclo_piloto, periodo, referencia),
  CONSTRAINT fk_indicador_agregado_empresa FOREIGN KEY (id_empresa)
    REFERENCES empresa(id_empresa) ON DELETE CASCADE,
  CONSTRAINT fk_indicador_agregado_ciclo FOREIGN KEY (id_ciclo_piloto)
    REFERENCES ciclo_piloto(id_ciclo_piloto) ON DELETE CASCADE,
  -- k-anonimato: nenhuma célula do painel existe com menos de 5 respondentes
  CONSTRAINT ck_indicador_agregado_n CHECK (n_respondentes >= 5)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ============================================================================
-- 9. TRIGGERS E PROCEDURES
-- ============================================================================
DELIMITER $$

-- 9.1 Vigência única por pergunta (impede sobreposição de faixas)
CREATE TRIGGER tg_pergunta_bi BEFORE INSERT ON pergunta
FOR EACH ROW
BEGIN
  DECLARE v_conflito INT DEFAULT 0;
  SELECT COUNT(*) INTO v_conflito
    FROM pergunta p
   WHERE p.instrumento     = NEW.instrumento
     AND p.codigo          = NEW.codigo
     AND p.vigencia_inicio <= IFNULL(NEW.vigencia_fim, '9999-12-31')
     AND IFNULL(p.vigencia_fim, '9999-12-31') >= NEW.vigencia_inicio;
  IF v_conflito > 0 THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'Vigencia sobreposta: ja existe versao vigente para esta pergunta.';
  END IF;
END$$

CREATE TRIGGER tg_pergunta_bu BEFORE UPDATE ON pergunta
FOR EACH ROW
BEGIN
  DECLARE v_conflito INT DEFAULT 0;
  SELECT COUNT(*) INTO v_conflito
    FROM pergunta p
   WHERE p.instrumento     = NEW.instrumento
     AND p.codigo          = NEW.codigo
     AND p.id_pergunta    <> NEW.id_pergunta
     AND p.vigencia_inicio <= IFNULL(NEW.vigencia_fim, '9999-12-31')
     AND IFNULL(p.vigencia_fim, '9999-12-31') >= NEW.vigencia_inicio;
  IF v_conflito > 0 THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'Vigencia sobreposta: ja existe versao vigente para esta pergunta.';
  END IF;
END$$

-- 9.2 Soma dos setores não pode exceder o total de colaboradores
CREATE TRIGGER tg_setor_empresa_bi BEFORE INSERT ON setor_empresa
FOR EACH ROW
BEGIN
  DECLARE v_total INT DEFAULT 0;
  DECLARE v_soma  INT DEFAULT 0;
  SELECT total_colaboradores INTO v_total
    FROM empresa WHERE id_empresa = NEW.id_empresa;
  SELECT IFNULL(SUM(qtd_colaboradores), 0) INTO v_soma
    FROM setor_empresa WHERE id_empresa = NEW.id_empresa;
  IF v_soma + NEW.qtd_colaboradores > v_total THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'Soma dos setores excede o total de colaboradores da empresa.';
  END IF;
END$$

CREATE TRIGGER tg_setor_empresa_bu BEFORE UPDATE ON setor_empresa
FOR EACH ROW
BEGIN
  DECLARE v_total INT DEFAULT 0;
  DECLARE v_soma  INT DEFAULT 0;
  SELECT total_colaboradores INTO v_total
    FROM empresa WHERE id_empresa = NEW.id_empresa;
  SELECT IFNULL(SUM(qtd_colaboradores), 0) INTO v_soma
    FROM setor_empresa
   WHERE id_empresa = NEW.id_empresa
     AND id_setor_empresa <> NEW.id_setor_empresa;
  IF v_soma + NEW.qtd_colaboradores > v_total THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'Soma dos setores excede o total de colaboradores da empresa.';
  END IF;
END$$

CREATE TRIGGER tg_empresa_bu BEFORE UPDATE ON empresa
FOR EACH ROW
BEGIN
  DECLARE v_soma INT DEFAULT 0;
  IF NEW.total_colaboradores <> OLD.total_colaboradores THEN
    SELECT IFNULL(SUM(qtd_colaboradores), 0) INTO v_soma
      FROM setor_empresa WHERE id_empresa = NEW.id_empresa;
    IF v_soma > NEW.total_colaboradores THEN
      SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Total de colaboradores menor que a soma dos setores ja cadastrados.';
    END IF;
  END IF;
END$$

-- 9.3 Recálculo da pontuação Epworth
CREATE PROCEDURE sp_recalcula_epworth(IN p_id_avaliacao CHAR(36))
BEGIN
  DECLARE v_soma SMALLINT DEFAULT NULL;
  SELECT SUM(r.valor_numero) INTO v_soma
    FROM resposta r
    JOIN pergunta p ON p.id_pergunta = r.id_pergunta
   WHERE r.id_avaliacao = p_id_avaliacao
     AND p.codigo LIKE 'ESS-%';
  UPDATE avaliacao SET epworth_total = v_soma
   WHERE id_avaliacao = p_id_avaliacao;
END$$

CREATE TRIGGER tg_resposta_ai AFTER INSERT ON resposta
FOR EACH ROW
BEGIN
  CALL sp_recalcula_epworth(NEW.id_avaliacao);
END$$

CREATE TRIGGER tg_resposta_au AFTER UPDATE ON resposta
FOR EACH ROW
BEGIN
  CALL sp_recalcula_epworth(NEW.id_avaliacao);
END$$

CREATE TRIGGER tg_resposta_ad AFTER DELETE ON resposta
FOR EACH ROW
BEGIN
  CALL sp_recalcula_epworth(OLD.id_avaliacao);
END$$

-- 9.4 Carga de pergunta + opções (auxiliar da seção 10)
CREATE PROCEDURE sp_seed_pergunta(
  IN p_codigo     VARCHAR(15),
  IN p_etapa      TINYINT,
  IN p_ordem      SMALLINT,
  IN p_secao      VARCHAR(60),
  IN p_texto      VARCHAR(500),
  IN p_tipo       VARCHAR(10),
  IN p_ajuda      VARCHAR(500),
  IN p_nota       VARCHAR(500),
  IN p_cond_de    VARCHAR(15),
  IN p_cond_valor VARCHAR(100),
  IN p_opcoes     TEXT
)
BEGIN
  DECLARE v_id    CHAR(36) DEFAULT UUID();
  DECLARE v_resto TEXT     DEFAULT p_opcoes;
  DECLARE v_rot   VARCHAR(200);
  DECLARE v_ord   SMALLINT DEFAULT 0;
  DECLARE v_excl  TINYINT  DEFAULT 0;

  INSERT INTO pergunta
    (id_pergunta, instrumento, codigo, etapa, secao, ordem, texto, tipo,
     obrigatoria, ajuda, nota, condicional_de, condicional_valor,
     ativo, vigencia_inicio)
  VALUES
    (v_id, 'T0', p_codigo, p_etapa, p_secao, p_ordem, p_texto, p_tipo,
     1, p_ajuda, p_nota, p_cond_de, p_cond_valor, 1, CURRENT_DATE);

  IF p_opcoes IS NOT NULL AND p_opcoes <> '' THEN
    WHILE v_resto <> '' DO
      SET v_ord   := v_ord + 1;
      SET v_rot   := SUBSTRING_INDEX(v_resto, '|', 1);
      SET v_resto := IF(LOCATE('|', v_resto) > 0,
                        SUBSTRING(v_resto, LOCATE('|', v_resto) + 1), '');
      SET v_excl  := IF(LEFT(v_rot, 1) = '*', 1, 0);
      IF v_excl = 1 THEN SET v_rot := SUBSTRING(v_rot, 2); END IF;

      INSERT INTO opcao_resposta
        (id_opcao_resposta, id_pergunta, rotulo, ordem, exclusiva)
      VALUES (UUID(), v_id, v_rot, v_ord, v_excl);
    END WHILE;
  END IF;
END$$

DELIMITER ;

-- ============================================================================
-- 10. CARGA INICIAL — CATÁLOGO DO INSTRUMENTO T0
-- Prefixo * = opção exclusiva (desmarca as demais)
-- ============================================================================

-- 10.1 ETAPA 1 — Sobre você + Consentimento e contexto
CALL sp_seed_pergunta('Q01', 1, 1, 'Sobre você', 'Gênero', 'RADIO',
  NULL, NULL, NULL, NULL,
  'Feminino|Masculino|Não binário|Outro|Prefiro não informar');

CALL sp_seed_pergunta('Q02', 1, 2, 'Sobre você', 'Faixa etária', 'RADIO',
  NULL, NULL, NULL, NULL,
  'Menos de 18 anos|18 a 24 anos|25 a 34 anos|35 a 44 anos|45 a 54 anos|55 a 64 anos|65 anos ou mais');

CALL sp_seed_pergunta('Q03', 1, 3, 'Consentimento e contexto', 'CPF do participante', 'TEXTO',
  'Usado apenas para identificação interna e vinculação ao seu cadastro. Não é exibido para a sua empresa.',
  'Em relatórios aparece mascarado como ***.999.999-**.', NULL, NULL, NULL);

CALL sp_seed_pergunta('Q04', 1, 4, 'Consentimento e contexto', 'Telefone celular (WhatsApp)', 'TEXTO',
  'Usado para enviar o convite e as interações do programa pelo WhatsApp. Não é exibido para a sua empresa.',
  'Em relatórios aparece mascarado como **99-**99.', NULL, NULL, NULL);

CALL sp_seed_pergunta('Q05', 1, 5, 'Consentimento e contexto',
  'Você tem algum diagnóstico de sono informado por profissional de saúde?', 'RADIO',
  NULL, NULL, NULL, NULL, 'Não|Sim');

CALL sp_seed_pergunta('Q05_DIAG', 1, 6, 'Consentimento e contexto', 'Qual diagnóstico?', 'LISTA',
  NULL, NULL, 'Q05', 'Sim',
  'Insônia crônica|Insônia de curto prazo|Apneia obstrutiva do sono|Apneia central do sono|Hipersonia (sonolência excessiva diurna)|Narcolepsia|Síndrome das pernas inquietas|Transtorno do ritmo circadiano — atraso de fase|Transtorno do ritmo circadiano por trabalho em turnos|Parassonias (sonambulismo, terror noturno, pesadelos)|Ronco primário|Bruxismo do sono|Outro|Prefiro não informar');

CALL sp_seed_pergunta('Q06', 1, 7, 'Consentimento e contexto',
  'Qual é o seu turno de trabalho habitual?', 'MULTI',
  'Marque todos os turnos que se aplicam à sua rotina.', NULL, NULL, NULL,
  'Manhã|Tarde|Noite');

CALL sp_seed_pergunta('Q07', 1, 8, 'Consentimento e contexto',
  'Li e aceito o Termo de Participação e Tratamento de Dados.', 'RADIO',
  NULL, NULL, NULL, NULL, 'Sim, li e aceito|Não aceito');

CALL sp_seed_pergunta('Q08', 1, 9, 'Consentimento e contexto',
  'Autorizo o contato pelo WhatsApp para as interações do programa.', 'RADIO',
  NULL, NULL, NULL, NULL, 'Sim|Não');

CALL sp_seed_pergunta('Q09', 1, 10, 'Consentimento e contexto',
  'Horário que prefere responder mensagens.', 'MULTI',
  'Marque todos os horários em que você pode responder mensagens.', NULL, NULL, NULL,
  'Manhã (6h–12h)|Tarde (12h–18h)|Noite (18h–22h)|Indiferente');

-- 10.2 ETAPA 2 — Hábitos e rotina de sono
CALL sp_seed_pergunta('Q10', 2, 11, NULL,
  'Em dias úteis, que horas você costuma dormir e acordar?', 'HORA2',
  NULL, NULL, NULL, NULL, NULL);

CALL sp_seed_pergunta('Q11', 2, 12, NULL,
  'No fim de semana, que horas você costuma dormir e acordar?', 'HORA2',
  NULL, NULL, NULL, NULL, NULL);

CALL sp_seed_pergunta('Q12', 2, 13, NULL,
  'Quanto tempo você leva, em média, para adormecer?', 'RADIO',
  NULL, NULL, NULL, NULL,
  'Menos de 15 minutos|De 15 a 30 minutos|De 30 a 60 minutos|Mais de 1 hora');

CALL sp_seed_pergunta('Q13', 2, 14, NULL,
  'Com que frequência você acorda durante a noite?', 'RADIO',
  NULL, NULL, NULL, NULL,
  'Nunca|1 a 2 vezes por semana|3 a 4 vezes por semana|Quase todas as noites');

CALL sp_seed_pergunta('Q14', 2, 15, NULL,
  'Em que horário você costuma consumir a última cafeína do dia (café, energético, refrigerante)?', 'RADIO',
  NULL, NULL, NULL, NULL,
  'Não consumo|Antes das 12h|Entre 12h e 18h|Após 18h|Após 20h');

CALL sp_seed_pergunta('Q15', 2, 16, NULL,
  'Quantas doses de cafeína você consome por dia, em média?', 'RADIO',
  NULL, NULL, NULL, NULL, 'Nenhuma|1 a 2|3 a 4|5 ou mais');

CALL sp_seed_pergunta('Q16', 2, 17, NULL,
  'Quanto tempo você passa usando telas (celular, computador, TV) antes de se preparar para dormir?', 'RADIO',
  NULL, NULL, NULL, NULL,
  'Menos de 30 minutos|De 30 a 60 minutos|De 1 a 2 horas|Mais de 2 horas');

-- 10.3 ETAPA 3 — Qualidade, recuperação e repercussões
CALL sp_seed_pergunta('Q17', 3, 18, NULL,
  'Como você avalia a qualidade do seu sono em geral?', 'RADIO',
  NULL, NULL, NULL, NULL, 'Boa|Razoável|Ruim');

CALL sp_seed_pergunta('Q18', 3, 19, NULL,
  'Como você costuma se sentir ao acordar?', 'RADIO',
  NULL, NULL, NULL, NULL, 'Descansado|Um pouco cansado|Muito cansado');

CALL sp_seed_pergunta('Q19', 3, 20, NULL,
  'Na última semana, em quantas manhãs você acordou com sensação de descanso?', 'RADIO',
  NULL, NULL, NULL, NULL, 'Nenhuma|1 a 2 manhãs|3 a 4 manhãs|5 ou mais manhãs');

CALL sp_seed_pergunta('Q20', 3, 21, 'Repercussões diurnas',
  'Qual estado de humor melhor descreve a maior parte dos seus dias?', 'RADIO',
  NULL, NULL, NULL, NULL, 'Bem-disposto|Tranquilo|Irritado|Desanimado');

CALL sp_seed_pergunta('Q21', 3, 22, 'Repercussões diurnas',
  'Como você avalia sua clareza mental e capacidade de concentração no trabalho?', 'RADIO',
  NULL, NULL, NULL, NULL, 'Boa|Oscilando|Difícil');

-- 10.4 ETAPA 4 — Contexto pessoal, ambiente e sinais de alerta
CALL sp_seed_pergunta('Q22', 4, 23, NULL,
  'Você costuma acordar antes do horário desejado e tem dificuldade para voltar a dormir?', 'RADIO',
  NULL, NULL, NULL, NULL, 'Nunca|Às vezes|Frequentemente|Sempre');

CALL sp_seed_pergunta('Q23', 4, 24, NULL,
  'Como você avalia a luminosidade do seu ambiente de dormir?', 'RADIO',
  NULL, NULL, NULL, NULL, 'Adequada|Um pouco clara|Muito clara');

CALL sp_seed_pergunta('Q24', 4, 25, NULL,
  'Como você avalia o ruído do seu ambiente de dormir?', 'RADIO',
  NULL, NULL, NULL, NULL, 'Silencioso|Ruído moderado|Muito ruidoso');

CALL sp_seed_pergunta('Q25', 4, 26, NULL,
  'Alguma destas condições se aplica à sua rotina?', 'MULTI',
  'Marque todas que se aplicarem.', NULL, NULL, NULL,
  'Filhos pequenos|Cuidado de familiares|Trabalho em turno noturno|Duas ou mais jornadas|Faço uso de Medicações|Outros (informar)|*Nenhuma das opções');

CALL sp_seed_pergunta('Q25_OUTROS', 4, 27, NULL,
  'Descreva outros fatores', 'TEXTO',
  NULL, NULL, 'Q25', 'Outros (informar)', NULL);

CALL sp_seed_pergunta('Q26', 4, 28, NULL,
  'Antes de dormir, você tem pensamentos recorrentes ou dificuldade de desconectar do trabalho?', 'RADIO',
  NULL, NULL, NULL, NULL, 'Nunca|Às vezes|Frequentemente|Sempre');

CALL sp_seed_pergunta('Q27', 4, 29, 'Segurança e sinais de alerta',
  'Alguém já relatou que você ronca intensamente?', 'RADIO',
  NULL, NULL, NULL, NULL, 'Não|Não sei|Sim, ocasionalmente|Sim, frequentemente');

CALL sp_seed_pergunta('Q28', 4, 30, 'Segurança e sinais de alerta',
  'Alguém já observou pausas na sua respiração enquanto você dormia, ou você já acordou com sensação de sufocamento ou engasgo?', 'RADIO',
  NULL, NULL, NULL, NULL, 'Não|Não sei|Sim');

-- 10.5 ETAPA 5 — Escala de Sonolência de Epworth
CALL sp_seed_pergunta('ESS-01', 5, 31, NULL, 'Sentado lendo', 'NUMERO', NULL, NULL, NULL, NULL, NULL);
CALL sp_seed_pergunta('ESS-02', 5, 32, NULL, 'Assistindo televisão', 'NUMERO', NULL, NULL, NULL, NULL, NULL);
CALL sp_seed_pergunta('ESS-03', 5, 33, NULL, 'Sentado, inativo, em local público', 'NUMERO', NULL, NULL, NULL, NULL, NULL);
CALL sp_seed_pergunta('ESS-04', 5, 34, NULL, 'Como passageiro em veículo por uma hora, sem parar', 'NUMERO', NULL, NULL, NULL, NULL, NULL);
CALL sp_seed_pergunta('ESS-05', 5, 35, NULL, 'Deitado para descansar à tarde, quando as circunstâncias permitem', 'NUMERO', NULL, NULL, NULL, NULL, NULL);
CALL sp_seed_pergunta('ESS-06', 5, 36, NULL, 'Sentado conversando com alguém', 'NUMERO', NULL, NULL, NULL, NULL, NULL);
CALL sp_seed_pergunta('ESS-07', 5, 37, NULL, 'Sentado tranquilamente após o almoço, sem álcool', 'NUMERO', NULL, NULL, NULL, NULL, NULL);
CALL sp_seed_pergunta('ESS-08', 5, 38, NULL, 'Em veículo parado temporariamente no trânsito', 'NUMERO', NULL, NULL, NULL, NULL, NULL);

DROP PROCEDURE IF EXISTS sp_seed_pergunta;

-- ============================================================================
-- 11. VERIFICAÇÃO
-- ============================================================================
SELECT etapa,
       COUNT(*) AS perguntas,
       SUM(secao IS NOT NULL) AS com_secao,
       SUM(condicional_de IS NOT NULL) AS condicionais
  FROM pergunta
 WHERE instrumento = 'T0' AND ativo = 1
 GROUP BY etapa
 ORDER BY etapa;

SELECT COUNT(*) AS total_opcoes FROM opcao_resposta;