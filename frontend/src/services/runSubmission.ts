import getWebR, { resetWebR } from "src/services/webr";
import type { REnvironment, WebR } from "webr";
import { WebRError } from "webr";

// Upper bound for running the user's code plus all test cases. It doesn't
// include the time it takes webR to start up.
export const TIME_LIMIT_MS = 10_000;

interface RawOutputEntry {
    type: string;
    data: unknown;
}

export interface TestResult {
    passed: boolean;
    message?: string;
}

export interface SubmissionResult {
    output: string;
    testResults: TestResult[] | null; // null means the user's code failed, so tests were skipped
}

class TimeoutError extends Error {}

function parseOutput(output: RawOutputEntry[]) {
    const text = output
        .filter((e) => e.type === "stdout" || e.type === "stderr")
        .map((e) => String(e.data))
        .join("\n");
    return text === "" ? "Code Successfully Submitted ✨" : text;
}

function errorText(err: unknown) {
    return err instanceof WebRError ? err.message : String(err);
}

function withTimeout<T>(promise: Promise<T>, ms: number): Promise<T> {
    let timer: ReturnType<typeof setTimeout> | undefined;
    const timeout = new Promise<never>((_, reject) => {
        timer = setTimeout(() => reject(new TimeoutError()), ms);
    });
    return Promise.race([promise, timeout]).finally(() => clearTimeout(timer));
}

async function evaluate(
    webR: WebR,
    code: string,
    testCodes: string[],
): Promise<SubmissionResult> {
    const shelter = await new webR.Shelter();
    try {
        const env = (await shelter.evalR(
            "new.env(parent = globalenv())",
        )) as REnvironment;

        let output: string;
        try {
            const result = await shelter.captureR(code, {
                env: env,
                withAutoprint: true,
            });
            output = parseOutput(result.output);
        } catch (err) {
            return { output: errorText(err), testResults: null };
        }

        const testResults: TestResult[] = [];
        for (const testCode of testCodes) {
            try {
                await shelter.captureR(testCode, { env: env });
                testResults.push({ passed: true });
            } catch (err) {
                testResults.push({ passed: false, message: errorText(err) });
            }
        }
        return { output, testResults };
    } finally {
        await shelter.purge();
    }
}

export async function runSubmission(
    code: string,
    testCodes: string[],
): Promise<SubmissionResult> {
    const webR = await getWebR();
    try {
        return await withTimeout(evaluate(webR, code, testCodes), TIME_LIMIT_MS);
    } catch (err) {
        if (!(err instanceof TimeoutError)) {
            throw err;
        }
        // The R worker is still busy (most likely an infinite loop) and can't
        // be interrupted, so throw it away and start over.
        resetWebR();
        return {
            output:
                `Time limit exceeded: your code ran for more than ` +
                `${TIME_LIMIT_MS / 1000} seconds and was stopped. ` +
                `Check for infinite loops or very long-running computations.`,
            testResults: null,
        };
    }
}
