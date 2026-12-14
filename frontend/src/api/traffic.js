import { get } from './request'
export const getSnapshot = (day, clock, signal) =>
  get('traffic', { time: day + 'T' + clock + ':00Z' }, signal)
