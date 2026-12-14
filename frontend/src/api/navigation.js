import { get } from './request'
export const getMap = (signal, region) => get('map', { region }, signal)
export const getRoute = (params, signal) => get('route', params, signal)
export const compareRoutes = (params, signal) => get('compare', params, signal)
