import { ref, shallowRef, watchEffect } from 'vue'

// 只跟踪请求参数。切换页面或参数后，旧请求不能覆盖新结果。
export function useRequest(load) {
  const data = shallowRef(null)
  const error = ref('')
  watchEffect((onCleanup) => {
    const controller = new AbortController()
    const { signal } = controller
    onCleanup(() => controller.abort())
    data.value = null
    error.value = ''
    load(signal)
      .then((result) => {
        if (!signal.aborted) data.value = result
      })
      .catch((e) => {
        if (!signal.aborted) error.value = e.message
      })
  })
  return { data, error }
}
