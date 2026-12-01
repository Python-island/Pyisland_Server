// 将加载、错误和取消逻辑集中起来，防止旧页面的慢请求覆盖新页面的数据。
import { ref, watch } from 'vue'

export function useAsyncResource(source, loader) {
  const data = ref(null)
  const error = ref(null)
  const loading = ref(true)
  const version = ref(0)

  watch([source, version], async ([parameters], _, onCleanup) => {
    const controller = new AbortController()
    // 同步登记清理函数，路由改变或组件卸载时立即取消这轮请求。
    onCleanup(() => controller.abort())
    data.value = null
    error.value = null
    loading.value = true
    try {
      const result = await loader(parameters, controller.signal)
      if (!controller.signal.aborted) data.value = result
    } catch (requestError) {
      if (!controller.signal.aborted) error.value = requestError
    } finally {
      if (!controller.signal.aborted) loading.value = false
    }
  }, { immediate: true })

  return { data, error, loading, reload: () => { version.value += 1 } }
}
