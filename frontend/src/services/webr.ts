import { WebR } from "webr";

let instance: Promise<WebR> | null = null;

export default async function getWebR(): Promise<WebR> {
    if (instance === null) {
        const webR = new WebR();
        instance = (async () => {
            await webR.init();
            await webR.installPackages(["testthat"]);
            return webR;
        })();
        instance.catch(() => {
            instance = null;
        });
    }

    return instance;
}

/**
 * Kill the current webR worker (e.g. one stuck in an infinite loop) and start
 * a fresh one in the background so the next submission doesn't wait for it.
 */
export function resetWebR(): void {
    const current = instance;
    instance = null;
    current?.then((webR) => webR.close()).catch(() => {});
    getWebR().catch(() => {});
}
