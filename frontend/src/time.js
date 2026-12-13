export const defaultDay = '2014-12-04'
export const times = Array.from(
  { length: 48 },
  (_, i) => String(Math.floor(i / 2)).padStart(2, '0') + (i % 2 ? ':30' : ':00'),
)
export const defaultTarget = '08:30'
