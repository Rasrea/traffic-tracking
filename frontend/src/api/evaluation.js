import { get } from './request'
export const evaluate = (day, inflowWeight, signal) =>
  get('evaluate', { day, dataset: 'combined', inflow_weight: inflowWeight }, signal)
