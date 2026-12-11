export function onlyDigits(value: string): string {
  return value.replace(/\D/g, '');
}

/** Máscara 000.000.000-00 aplicada enquanto a pessoa digita. */
export function maskCpf(value: string): string {
  const d = onlyDigits(value).slice(0, 11);
  const p1 = d.slice(0, 3);
  const p2 = d.slice(3, 6);
  const p3 = d.slice(6, 9);
  const p4 = d.slice(9, 11);
  let out = p1;
  if (p2) out += `.${p2}`;
  if (p3) out += `.${p3}`;
  if (p4) out += `-${p4}`;
  return out;
}

function checkDigit(digits: number[], factorStart: number): number {
  let sum = 0;
  for (let i = 0; i < digits.length; i++) sum += (digits[i] as number) * (factorStart - i);
  const mod = (sum * 10) % 11;
  return mod === 10 ? 0 : mod;
}

/** Valida os dois dígitos verificadores do CPF e rejeita sequências repetidas. */
export function isValidCpf(value: string): boolean {
  const d = onlyDigits(value);
  if (d.length !== 11 || /^(\d)\1{10}$/.test(d)) return false;
  const nums = d.split('').map(Number);
  return checkDigit(nums.slice(0, 9), 10) === nums[9] && checkDigit(nums.slice(0, 10), 11) === nums[10];
}
