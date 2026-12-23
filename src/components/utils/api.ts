// 採点APIを呼び出すための合言葉。起動時にPython側が作り、画面のURLの「#token=」で渡す。
// 「#」以降は通信に含まれないため、外部に送られることはない。
const token = new URLSearchParams(window.location.hash.slice(1)).get('token') ?? ''

export function apiFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers)
  headers.set('X-App-Token', token)
  return fetch(path, { ...init, headers })
}
