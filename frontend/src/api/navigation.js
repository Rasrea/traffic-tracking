import { get } from './request'
export const getMap = (signal) => get('map', {}, signal)
export const getRoute = (params, signal) => get('route', params, signal)
export const compareRoutes = (params, signal) => get('compare', params, signal)
