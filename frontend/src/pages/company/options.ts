export const SECTORS = [
  { value: 'INFORMATION_TECHNOLOGY', label: 'Tecnologia da informação' },
  { value: 'HEALTH', label: 'Saúde' },
  { value: 'EDUCATION', label: 'Educação' },
  { value: 'INDUSTRY', label: 'Indústria' },
  { value: 'COMMERCE', label: 'Comércio' },
  { value: 'FINANCIAL_SERVICES', label: 'Serviços financeiros' },
  { value: 'SERVICES', label: 'Serviços' },
  { value: 'AGRIBUSINESS', label: 'Agronegócio' },
  { value: 'PUBLIC_SECTOR', label: 'Setor público' },
  { value: 'OTHER', label: 'Outro' },
];

export const SIZES = [
  { value: 'MEI', label: 'Microempreendedor individual (MEI)' },
  { value: 'ME', label: 'Microempresa (ME)' },
  { value: 'EPP', label: 'Empresa de pequeno porte (EPP)' },
  { value: 'MEDIUM', label: 'Média empresa' },
  { value: 'LARGE', label: 'Grande empresa' },
];

export const CHANNELS = [
  { value: 'EMAIL', label: 'E-mail' },
  { value: 'PHYSICAL_BOARD', label: 'Mural físico' },
  { value: 'INTRANET', label: 'Intranet' },
  { value: 'WHATSAPP_GROUPS', label: 'Grupos de WhatsApp' },
  { value: 'OTHER', label: 'Outro' },
];

export const STEP_TITLES = ['Identificação', 'Estrutura', 'Contatos', 'Contexto', 'Conformidade'];

export const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export const ACCEPTANCE_TEXTS = {
  data_processing:
    'Aceito o termo de tratamento de dados, em que a empresa atua como controladora e a plataforma INTEGRA como operadora.',
  brand_use: 'Autorizo o uso do logo e do nome da empresa nas comunicações do projeto.',
  employee_communication: 'Declaro que a empresa comunicará os colaboradores sobre o programa.',
} as const;
