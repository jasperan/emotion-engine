/** Turn a failed response into a sentence that says what happened and what to do. */
export function describeFailure(status: number, body: string): string {
	if (status === 0) {
		return 'The simulation server is not answering. Check that the backend is running, then try again.';
	}
	const detail = readDetail(body);
	if (/connection attempts failed|connection refused|connect error/i.test(detail)) {
		return 'The server could not reach its language model. Start the model, or point the server at another one, then try again.';
	}
	if (/^Failed to generate valid scenario/.test(detail)) {
		return 'The language model did not write a scene the server could use. Try again, or describe it in simpler terms.';
	}
	if (detail) return detail;
	return status >= 500
		? `The server failed with error ${status}. Its log has the details.`
		: `The server refused the request (error ${status}).`;
}

function readDetail(body: string): string {
	let parsed: unknown;
	try {
		parsed = JSON.parse(body);
	} catch {
		// Plain-text bodies such as the rate limiter's; an HTML error page is no use to a reader.
		return body.trim().startsWith('<') ? '' : body.trim().slice(0, 300);
	}
	const detail = (parsed as { detail?: unknown } | null)?.detail;
	if (typeof detail === 'string') return detail;
	if (Array.isArray(detail)) {
		// Validation errors: [{ loc: ['body', 'name'], msg: 'Field required' }]
		return detail
			.map((item: { loc?: unknown[]; msg?: string }) => {
				const field = (item.loc ?? []).filter((part) => part !== 'body').join(' ');
				return field ? `${field}: ${item.msg}` : item.msg;
			})
			.join('. ');
	}
	return '';
}
