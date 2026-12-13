export async function get(path, params = {}, signal) {
  const query = new URLSearchParams(params).toString()
  const response = await fetch('/api/' + path + (query ? '?' + query : ''), { signal })
  const data = await response.json()
  if (!response.ok) throw new Error(data.error || '请求失败')
  return data
}
