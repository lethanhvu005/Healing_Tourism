export function formatVnd(amountVnd: number | bigint): string {
  const safeInteger = typeof amountVnd === 'bigint' ? amountVnd : Math.round(Number(amountVnd) || 0);
  return new Intl.NumberFormat('vi-VN', {
    style: 'currency',
    currency: 'VND',
    maximumFractionDigits: 0,
  }).format(safeInteger);
}
