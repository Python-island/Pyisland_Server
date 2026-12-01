// Node 自带测试运行器验证真实 axios 拦截器，不依赖浏览器或真实用户数据。
import test from 'node:test'
import assert from 'node:assert/strict'
import axios, { AxiosError } from 'axios'
import { createTokenSession } from '../src/auth/tokenSession.js'
import { installAuthTransport } from '../src/auth/transport.js'
import { safeReturnPath } from '../src/auth/redirect.js'

const original = { access: 'access-old', refresh: 'refresh-old' }
const rotated = { access: 'access-new', refresh: 'refresh-new' }
function deferred() {
  let resolve
  const promise = new Promise((done) => { resolve = done })
  return { promise, resolve }
}
function ok(config, data = {}) { return { config, data, status: 200, statusText: 'OK', headers: {} } }
function unauthorized(config) {
  return Promise.reject(new AxiosError('Unauthorized', 'ERR_BAD_REQUEST', config, null,
    { ...ok(config, { detail: 'Expired' }), status: 401 }))
}
function setup(adapter, refreshAdapter) {
  const session = createTokenSession()
  session.replace(original)
  const api = axios.create({ baseURL: '/api/', adapter })
  const refreshApi = axios.create({ baseURL: '/api/', adapter: refreshAdapter })
  let expired = 0
  const transport = installAuthTransport(api, refreshApi, session, {
    origin: 'https://forum.test', onExpired: () => { expired += 1 },
  })
  return { session, api, transport, getExpired: () => expired }
}

test('多个同时返回的 401 只刷新一次，并保存轮换后的两个令牌', async () => {
  const started = deferred(), finish = deferred()
  let refreshes = 0
  const state = setup((config) => config.headers.get('Authorization') === 'Bearer access-new'
    ? Promise.resolve(ok(config)) : unauthorized(config), async (config) => {
    refreshes += 1
    assert.equal(config.headers.get('Authorization'), undefined)
    started.resolve()
    await finish.promise
    return ok(config, rotated)
  })
  const requests = Promise.all([state.api.get('a/'), state.api.get('b/'), state.api.get('c/')])
  await started.promise
  finish.resolve()
  await requests
  assert.equal(refreshes, 1)
  assert.deepEqual(state.session.snapshot().tokens, rotated)
})

test('较晚到达的旧 401 复用新 access，不重复刷新', async () => {
  const late = deferred()
  let refreshes = 0
  const state = setup(async (config) => {
    if (config.headers.get('Authorization') === 'Bearer access-new') return ok(config)
    if (config.url === 'late/') await late.promise
    return unauthorized(config)
  }, async (config) => { refreshes += 1; return ok(config, rotated) })
  const delayed = state.api.get('late/')
  await state.api.get('first/')
  late.resolve()
  await delayed
  assert.equal(refreshes, 1)
})

test('重试仍然 401 时停止，不循环刷新', async () => {
  let refreshes = 0, requests = 0
  const state = setup((config) => { requests += 1; return unauthorized(config) }, async (config) => {
    refreshes += 1
    return ok(config, rotated)
  })
  await assert.rejects(state.api.get('me/'))
  assert.equal(requests, 2)
  assert.equal(refreshes, 1)
  assert.equal(state.getExpired(), 1)
  assert.equal(state.session.snapshot().tokens, null)
})

test('刷新失败统一清理一次会话，等待请求都结束', async () => {
  let refreshes = 0
  const state = setup(unauthorized, (config) => { refreshes += 1; return unauthorized(config) })
  const results = await Promise.allSettled([state.api.get('a/'), state.api.get('b/')])
  assert.ok(results.every((result) => result.status === 'rejected'))
  assert.equal(refreshes, 1)
  assert.equal(state.getExpired(), 1)
  assert.equal(state.session.snapshot().tokens, null)
})

test('外站和非 API 请求不附加本站令牌，也不刷新', async () => {
  let refreshes = 0
  const state = setup((config) => {
    assert.equal(config.headers.get('Authorization'), undefined)
    return unauthorized(config)
  }, () => { refreshes += 1; throw new Error('不应执行刷新') })
  for (const url of ['https://elsewhere.test/api/me/', '//elsewhere.test/api/me/', '/outside/']) {
    await assert.rejects(state.api.get(url))
  }
  await assert.rejects(state.api.post('auth/login/', {}, { skipAuth: true }))
  assert.equal(refreshes, 0)
  assert.deepEqual(state.session.snapshot().tokens, original)
})

test('刷新期间退出或重新登录，迟到的响应不能恢复旧会话', async () => {
  for (const replacement of [null, { access: 'other-access', refresh: 'other-refresh' }]) {
    const started = deferred(), finish = deferred()
    const state = setup(unauthorized, async (config) => {
      started.resolve()
      await finish.promise
      return ok(config, rotated)
    })
    const request = state.api.get('me/')
    await started.promise
    state.session.replace(replacement)
    finish.resolve()
    await assert.rejects(request)
    assert.deepEqual(state.session.snapshot().tokens, replacement)
    assert.equal(state.getExpired(), 0)
  }
})

test('退出等待正在进行的刷新，能够取得当前的 refresh', async () => {
  const started = deferred(), finish = deferred()
  const state = setup((config) => config.headers.get('Authorization') === 'Bearer access-new'
    ? Promise.resolve(ok(config)) : unauthorized(config), async (config) => {
    started.resolve()
    await finish.promise
    return ok(config, rotated)
  })
  const request = state.api.get('me/')
  await started.promise
  const waiting = state.transport.waitForRefresh()
  finish.resolve()
  await waiting
  assert.equal(state.session.snapshot().tokens.refresh, rotated.refresh)
  await request
})

test('损坏或被禁用的 localStorage 不影响启动，退出删除持久化值', () => {
  let saved = 'broken-json'
  const storage = { getItem: () => saved, setItem: (_key, value) => { saved = value }, removeItem: () => { saved = null } }
  const session = createTokenSession(storage)
  assert.equal(session.snapshot().tokens, null)
  session.replace(original)
  assert.deepEqual(createTokenSession(storage).snapshot().tokens, original)
  session.replace(null)
  assert.equal(saved, null)
  assert.doesNotThrow(() => createTokenSession({ getItem() { throw new Error('disabled') } }).replace(original))
})

test('回跳仅接受站内页面，认证页与外站地址回到首页', () => {
  assert.equal(safeReturnPath('/account?tab=info#top'), '/account?tab=info#top')
  for (const path of ['//evil.test', '/\\evil.test', 'https://evil.test', 'javascript:alert(1)', '/login', '/register?redirect=/account', ['/', '/account']]) {
    assert.equal(safeReturnPath(path), '/')
  }
})
