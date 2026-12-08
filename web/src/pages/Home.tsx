import avatar from "../assets/avatar.png";
import { useI18n } from "../i18n-context";
import { site } from "../site";
import { usePageTitle } from "../usePageTitle";

export function Home() {
    const { t } = useI18n();

    usePageTitle(t("meta.title"));

    return (
        <main className="hero flex-1">
            <div className="hero-content flex-col py-12 text-center">
                <div className="avatar">
                    <div className="w-28 rounded-full ring-2 ring-primary ring-offset-2 ring-offset-base-100 sm:w-32">
                        <img src={avatar} alt={t("brand.name")} />
                    </div>
                </div>
                <h1 className="text-4xl font-bold sm:text-6xl">
                    {t("brand.name")}
                </h1>
                <p className="max-w-2xl text-lg text-base-content/80">
                    {t("hero.brief")}
                </p>
                <a
                    className="btn btn-primary"
                    href={site.inviteUrl}
                    target="_blank"
                    rel="noreferrer"
                >
                    {t("hero.invite")}
                </a>
            </div>
        </main>
    );
}
