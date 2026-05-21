const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export type Language = { code: string; name: string };

export async function fetchLanguages(): Promise<Language[]> {
	const res = await fetch(`${API_BASE}/api/languages`, { cache: "no-store" });
	if (!res.ok) throw new Error("Failed to fetch languages");
	const data = await res.json();
	return data.languages as Language[];
}

export async function createJob(params: {
	file: File;
	src_lang: string;
	tgt_lang: string;
	quality: number;
}): Promise<{ job_id: string; status: string }> {
	const fd = new FormData();
	fd.set("file", params.file);
	fd.set("src_lang", params.src_lang);
	fd.set("tgt_lang", params.tgt_lang);
	fd.set("quality", String(params.quality));
	const res = await fetch(`${API_BASE}/api/jobs`, {
		method: "POST",
		body: fd,
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || "Failed to start job");
	}
	return res.json();
}

export type JobStatus = {
	job_id: string;
	status: "queued" | "running" | "completed" | "failed" | "canceled";
	progress: number;
	message?: string;
	result_url?: string;
};

export async function getJob(jobId: string): Promise<JobStatus> {
	const res = await fetch(`${API_BASE}/api/jobs/${jobId}`, { cache: "no-store" });
	if (!res.ok) throw new Error("Failed to get job");
	return res.json();
}

export function resultUrl(relativeUrl: string): string {
	if (relativeUrl.startsWith("http")) return relativeUrl;
	return `${API_BASE}${relativeUrl}`;
}


