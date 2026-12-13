import { get } from './request'
export const evaluate = (day, dataset, signal) => get('evaluate', { day, dataset }, signal)
