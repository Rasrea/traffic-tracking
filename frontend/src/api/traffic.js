import { get } from './request'
export const getSnapshot = (day, clock, signal) =>
  get('nyctaxi', { time: day + 'T' + clock + ':00Z' }, signal)
