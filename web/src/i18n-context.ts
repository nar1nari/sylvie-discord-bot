import { createContext, useContext } from 'react'

export type TranslationNode = string | { [key: string]: TranslationNode }
export type Translations = { [key: string]: TranslationNode }

export type I18nContextValue = {
  locale: string
  available: string[]
  loading: boolean
  error: boolean
  t: (key: string, fallback?: string) => string
  setLocale: (locale: string) => void
}

export const I18nContext = createContext<I18nContextValue | null>(null)

export function lookup(tree: Translations, key: string): string | undefined {
  let node: TranslationNode | undefined = tree

  for (const part of key.split('.')) {
    if (typeof node !== 'object' || node === null) return undefined
    node = node[part]
  }

  return typeof node === 'string' ? node : undefined
}

export function useI18n(): I18nContextValue {
  const context = useContext(I18nContext)

  if (!context) {
    throw new Error('useI18n must be used inside I18nProvider')
  }

  return context
}
