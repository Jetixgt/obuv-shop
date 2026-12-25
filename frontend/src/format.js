// Цена: целые рубли без копеек, остальные суммы с двумя знаками
export function money(value) {
  const number = Number(value)
  return number.toLocaleString('ru-RU', {
    style: 'currency',
    currency: 'RUB',
    minimumFractionDigits: Number.isInteger(number) ? 0 : 2,
    maximumFractionDigits: 2,
  })
}

export const showDate = (iso) => iso.split('-').reverse().join('.')
