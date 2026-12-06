import styles from "src/pages/AboutPage/AboutPage.module.css";

const REPO_URL = "https://github.com/Mahan-RN/Rnold";

export default function AboutPage() {
    return (
        <div className={styles.flexContainer}>
            <h1>About Rnold</h1>
            <p>
                Rnold is a free and open-source online coding platform for
                learning the{" "}
                <a
                    href="https://www.r-project.org/about.html"
                    target="_blank"
                    rel="noopener noreferrer"
                >
                    R programming language
                </a>
                .
            </p>

            <h2>Why Rnold?</h2>
            <ul>
                <li>
                    <strong>Beginner friendly</strong>: no programming
                    background needed. The curriculum builds incrementally on
                    previous topics.
                </li>
                <li>
                    <strong>No setup needed</strong>: R runs right in your
                    browser, so there's no IDE to install and no dataset to hunt
                    down.
                </li>
                <li>
                    <strong>Auto-grading</strong>: get feedback on your solution
                    with a single click.
                </li>
                <li>
                    <strong>Free and open-source</strong>: no subscriptions, no
                    paywalls.
                </li>
            </ul>

            <h2>Scope</h2>
            <p>
                Rnold focuses on building a strong foundation in base R and,
                through it, key computer science ideas that apply to any dataset
                and any programming language. Packages such as tidyverse or
                ggplot are not covered at this time.
            </p>

            <h2>Learn More and Contribute</h2>
            <p>
                Source code, contribution guidelines, and more details are
                available on the{" "}
                <a href={REPO_URL} target="_blank" rel="noopener noreferrer">
                    GitHub repository
                </a>
                . Suggestions, new problem ideas, and bug reports are welcome
                via{" "}
                <a
                    href={`${REPO_URL}/issues`}
                    target="_blank"
                    rel="noopener noreferrer"
                >
                    GitHub issues
                </a>
                .
            </p>

            <h2>Privacy</h2>
            <p>
                When you sign up or log in with GitHub, Rnold stores the
                following information about your account:
            </p>
            <ul>
                <li>Your GitHub ID</li>
                <li>Your GitHub email</li>
                <li>Your GitHub username</li>
                <li>The date and time your account was created</li>
                <li>The date and time of your last login</li>
            </ul>
            <p>
                Rnold uses only essential cookies, which are required for
                authentication.
            </p>
            <p>
                Rnold uses{" "}
                <a
                    href="https://umami.is"
                    target="_blank"
                    rel="noopener noreferrer"
                >
                    Umami
                </a>
                , a privacy-friendly analytics service, to understand how the
                site is used. Umami does not use cookies, does not track you
                across websites, and does not collect any personal information.
                It only records anonymous, aggregate data such as page views,
                referring sites, browser and device type, and country.
            </p>

            <h2>Author</h2>
            <p>
                Designed, developed, and maintained by Mahan Rafieenaini, a
                Bachelor of Computer Science student at UBC with a prior Honours
                degree in Biology and a background in bioinformatics.
            </p>
            <ul>
                <li>
                    GitHub:{" "}
                    <a
                        href="https://github.com/Mahan-RN"
                        target="_blank"
                        rel="noopener noreferrer"
                    >
                        @Mahan-RN
                    </a>
                </li>
                <li>
                    LinkedIn:{" "}
                    <a
                        href="https://www.linkedin.com/in/mahan-rafieenaini/"
                        target="_blank"
                        rel="noopener noreferrer"
                    >
                        Mahan Rafieenaini
                    </a>
                </li>
            </ul>

            <h2>License</h2>
            <p>
                Rnold is licensed under the{" "}
                <a
                    href={`${REPO_URL}/blob/main/LICENSE`}
                    target="_blank"
                    rel="noopener noreferrer"
                >
                    GNU General Public License v3.0 (GPL-3.0)
                </a>
                .
            </p>
        </div>
    );
}
