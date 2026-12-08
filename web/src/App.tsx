import { BrowserRouter, Link, Navigate, Route, Routes } from "react-router-dom";

import { I18nProvider } from "./i18n";
import { useI18n } from "./i18n-context";
import { Home } from "./pages/Home";
import { PrivacyPolicy, TermsOfService } from "./pages/Legal";
import { site } from "./site";

const languageName = (code: string) =>
    new Intl.DisplayNames([code], { type: "language" }).of(code);

function LanguageSwitcher() {
    const { available, locale, setLocale, t } = useI18n();

    return (
        <div className="dropdown dropdown-end">
            <div
                tabIndex={0}
                role="button"
                className="btn btn-ghost btn-sm"
                aria-label={t("language.label")}
            >
                <svg
                    className="size-5"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                >
                    <path d="m5 8 6 6M4 14l6-6 2-3M2 5h12M7 2h1m14 20-5-10-5 10m2-4h6" />
                </svg>
                <svg
                    className="size-2 fill-current opacity-60"
                    viewBox="0 0 2048 2048"
                    aria-hidden="true"
                >
                    <path d="M1799 349l242 241-1017 1017L7 590l242-241 775 775 775-775z" />
                </svg>
            </div>
            <ul
                tabIndex={0}
                className="dropdown-content menu z-10 mt-3 w-44 rounded-box border border-base-300 bg-base-100 p-2 shadow-lg"
            >
                {available.map((code) => (
                    <li key={code}>
                        <button
                            type="button"
                            lang={code}
                            className={
                                code === locale ? "menu-active" : undefined
                            }
                            aria-pressed={code === locale}
                            onClick={() => {
                                setLocale(code);
                                (
                                    document.activeElement as HTMLElement | null
                                )?.blur();
                            }}
                        >
                            <span className="font-mono text-xs uppercase opacity-60">
                                {code}
                            </span>
                            <span className="capitalize">
                                {languageName(code)}
                            </span>
                        </button>
                    </li>
                ))}
            </ul>
        </div>
    );
}

function Navbar() {
    const { t } = useI18n();

    return (
        <header className="border-b border-base-300">
            <div className="navbar mx-auto max-w-5xl px-4">
                <div className="flex-1">
                    <Link className="btn btn-ghost text-xl" to="/">
                        {t("brand.name")}
                    </Link>
                </div>
                <LanguageSwitcher />
            </div>
        </header>
    );
}

function Footer() {
    const { t } = useI18n();

    return (
        <footer className="footer footer-center grid-flow-row border-t border-base-300 bg-base-200 p-6">
            <p>{t("footer.made_with")}</p>
            <nav className="flex flex-wrap justify-center gap-4">
                <a
                    className="link link-hover"
                    href={site.githubUrl}
                    target="_blank"
                    rel="noreferrer"
                >
                    {t("footer.source")}
                </a>
                <Link className="link link-hover" to="/privacy">
                    {t("footer.privacy")}
                </Link>
                <Link className="link link-hover" to="/terms">
                    {t("footer.terms")}
                </Link>
            </nav>
        </footer>
    );
}

function App() {
    return (
        <BrowserRouter>
            <I18nProvider>
                <div className="flex min-h-dvh flex-col">
                    <Navbar />
                    <Routes>
                        <Route path="/" element={<Home />} />
                        <Route path="/privacy" element={<PrivacyPolicy />} />
                        <Route path="/terms" element={<TermsOfService />} />
                        <Route path="*" element={<Navigate replace to="/" />} />
                    </Routes>
                    <Footer />
                </div>
            </I18nProvider>
        </BrowserRouter>
    );
}

export default App;
