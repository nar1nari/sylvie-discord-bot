import Markdown from "react-markdown";
import { Link } from "react-router-dom";
import remarkGfm from "remark-gfm";

import privacy from "../../legal/privacy.md?raw";
import terms from "../../legal/terms.md?raw";
import { useI18n } from "../i18n-context";
import { site } from "../site";
import { usePageTitle } from "../usePageTitle";

type LegalPageProps = {
    title: string;
    content: string;
};

function LegalPage({ content, title }: LegalPageProps) {
    const { t } = useI18n();

    usePageTitle(`${title} — ${t("brand.name")}`);

    return (
        <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-8 sm:py-12">
            <Link className="btn btn-ghost btn-sm mb-6" to="/">
                ← {t("legal.back")}
            </Link>
            <p className="mb-6 text-sm text-base-content/60">
                {t("legal.updated")}: {site.legalUpdated}
            </p>
            <article className="prose max-w-none wrap-break-word">
                <Markdown
                    remarkPlugins={[remarkGfm]}
                    components={{
                        table: ({ node: _node, ...props }) => (
                            <div className="overflow-x-auto">
                                <table {...props} />
                            </div>
                        ),
                    }}
                >
                    {content}
                </Markdown>
            </article>
        </main>
    );
}

export function PrivacyPolicy() {
    const { t } = useI18n();

    return <LegalPage title={t("footer.privacy")} content={privacy} />;
}

export function TermsOfService() {
    const { t } = useI18n();

    return <LegalPage title={t("footer.terms")} content={terms} />;
}
