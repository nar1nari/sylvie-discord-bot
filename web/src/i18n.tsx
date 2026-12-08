import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'

import {
  I18nContext,
  lookup,
  type I18nContextValue,
  type Translations,
} from './i18n-context'

type I18nResponse = {
  locale: string
  available: string[]
  translations: Translations
}

type Status = 'loading' | 'ready' | 'error'

const STORAGE_KEY = 'sylvie.locale'
const ENDPOINT = '/api/v1/web/i18n'

function endpoint(locale?: string): string {
  return locale ? `${ENDPOINT}?locale=${encodeURIComponent(locale)}` : ENDPOINT
}

function storedLocale(): string | undefined {
  try {
    return localStorage.getItem(STORAGE_KEY) ?? undefined
  } catch {
    return undefined
  }
}

function updateMeta(translations: Translations) {
  const description = lookup(translations, 'meta.description')
  const meta = document.querySelector('meta[name="description"]')

  if (description && meta) meta.setAttribute('content', description)
}

export function I18nProvider({ children }: { children: ReactNode }) {
  const [requested, setRequested] = useState<string | undefined>(storedLocale)
  const [data, setData] = useState<I18nResponse | null>(null)
  const [status, setStatus] = useState<Status>('loading')

  useEffect(() => {
    const controller = new AbortController()

    fetch(endpoint(requested), { signal: controller.signal })
      .then((response) => {
        if (!response.ok) {
          throw new Error(`i18n request failed: ${response.status}`)
        }
        return response.json() as Promise<I18nResponse>
      })
      .then((payload) => {
        setData(payload)
        setStatus('ready')
        document.documentElement.lang = payload.locale
        updateMeta(payload.translations)
      })
      .catch((cause: unknown) => {
        if (cause instanceof DOMException && cause.name === 'AbortError') return
        setStatus('error')
      })

    return () => controller.abort()
  }, [requested])

  const setLocale = useCallback(
    (locale: string) => {
      if (locale === data?.locale) return

      try {
        localStorage.setItem(STORAGE_KEY, locale)
      } catch {
        // Storage can be unavailable in private browsing modes.
      }

      setStatus('loading')
      setRequested(locale)
    },
    [data],
  )

  const t = useCallback(
    (key: string, fallback?: string) => {
      if (!data) return fallback ?? key
      return lookup(data.translations, key) ?? fallback ?? key
    },
    [data],
  )

  const value = useMemo<I18nContextValue>(
    () => ({
      locale: data?.locale ?? 'en',
      available: data?.available ?? ['en', 'ru'],
      loading: status === 'loading',
      error: status === 'error',
      t,
      setLocale,
    }),
    [data, status, t, setLocale],
  )

  if (!data) {
    if (status === 'loading') {
      return (
        <div className="flex min-h-screen items-center justify-center">
          <span className="loading loading-spinner loading-lg" aria-label="Loading" />
        </div>
      )
    }

    return (
      <div className="flex min-h-screen items-center justify-center p-6">
        <div role="alert" className="alert alert-error max-w-md">
          <span>Could not load translations. Please try again later.</span>
        </div>
      </div>
    )
  }

  if (status === 'error') {
    const message =
      lookup(data.translations, 'error.load') ??
      'Could not load translations. Please try again later.'

    return (
      <div className="flex min-h-screen items-center justify-center p-6">
        <div role="alert" className="alert alert-error max-w-md">
          <span>{message}</span>
        </div>
      </div>
    )
  }

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>
}
