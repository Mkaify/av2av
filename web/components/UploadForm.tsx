"use client";
import { useEffect, useMemo, useState } from "react";
import { createJob, fetchLanguages, getJob, JobStatus, resultUrl } from "@/lib/api";
import Progress from "./Progress";
import Recorder from "./Recorder";

const QUALITIES = [
	{ value: 240, label: "240p (Low, safest on low RAM)" },
	{ value: 360, label: "360p (Medium)" },
	{ value: 480, label: "480p (Higher quality)" }
];

export default function UploadForm() {
	const [langs, setLangs] = useState<{ code: string; name: string }[]>([]);
	const [file, setFile] = useState<File | null>(null);
	const [src, setSrc] = useState("en");
	const [tgt, setTgt] = useState("es");
	const [quality, setQuality] = useState(240);
	const [submitting, setSubmitting] = useState(false);
	const [job, setJob] = useState<JobStatus | null>(null);
	const [error, setError] = useState<string | null>(null);

	useEffect(() => {
		let mounted = true;
		(async () => {
			try {
				const data = await fetchLanguages();
				if (!mounted) return;
				setLangs(data);
			} catch (e: any) {
				// ignore
			}
		})();
		return () => {
			mounted = false;
		};
	}, []);

	useEffect(() => {
		if (!job || ["completed", "failed", "canceled"].includes(job.status)) return;
		const id = setInterval(async () => {
			try {
				const s = await getJob(job.job_id);
				setJob(s);
			} catch {
				// ignore
			}
		}, 1500);
		return () => clearInterval(id);
	}, [job?.job_id, job?.status]);

	const onSubmit = async (e: React.FormEvent) => {
		e.preventDefault();
		setError(null);
		if (!file) {
			setError("Please select or record a video.");
			return;
		}
		if (src === tgt) {
			setError("Source and target languages must be different.");
			return;
		}
		setSubmitting(true);
		try {
			const res = await createJob({ file, src_lang: src, tgt_lang: tgt, quality });
			setJob({ job_id: res.job_id, status: res.status as any, progress: 0 });
			setFile(null);
		} catch (e: any) {
			setError(e.message || "Failed to start job.");
		} finally {
			setSubmitting(false);
		}
	};

	const resultHref = useMemo(() => (job?.result_url ? resultUrl(job.result_url) : null), [job?.result_url]);

	return (
		<form onSubmit={onSubmit} className="space-y-6">
			<div className="grid grid-cols-1 md:grid-cols-2 gap-6">
				<div className="border rounded-lg p-4 bg-white shadow-sm">
					<label className="block text-sm font-medium mb-2">Upload video</label>
					<input
						type="file"
						accept="video/*"
						onChange={(e) => setFile(e.target.files?.[0] || null)}
						disabled={submitting || !!job && !["completed", "failed", "canceled"].includes(job.status)}
						className="block w-full text-sm"
					/>
					<p className="text-xs text-gray-500 mt-2">MP4/WebM recommended. Short clips work best on low RAM.</p>
					<div className="my-4">
						<div className="text-xs uppercase tracking-wide text-gray-500 mb-2">Or record from webcam</div>
						<Recorder onRecorded={setFile} disabled={submitting} />
					</div>
					{file ? <div className="mt-2 text-sm text-gray-700">Selected: {file.name}</div> : null}
				</div>
				<div className="border rounded-lg p-4 bg-white shadow-sm">
					<div className="grid gap-4">
						<div>
							<label className="block text-sm font-medium mb-1">Source language</label>
							<select
								value={src}
								onChange={(e) => setSrc(e.target.value)}
								className="w-full border rounded px-3 py-2"
							>
								{langs.map((l) => (
									<option key={l.code} value={l.code}>
										{l.name}
									</option>
								))}
							</select>
						</div>
						<div>
							<label className="block text-sm font-medium mb-1">Target language</label>
							<select
								value={tgt}
								onChange={(e) => setTgt(e.target.value)}
								className="w-full border rounded px-3 py-2"
							>
								{langs.map((l) => (
									<option key={l.code} value={l.code}>
										{l.name}
									</option>
								))}
							</select>
						</div>
						<div>
							<label className="block text-sm font-medium mb-1">Processing quality</label>
							<select
								value={quality}
								onChange={(e) => setQuality(parseInt(e.target.value, 10))}
								className="w-full border rounded px-3 py-2"
							>
								{QUALITIES.map((q) => (
									<option key={q.value} value={q.value}>
										{q.label}
									</option>
								))}
							</select>
							<p className="text-xs text-gray-500 mt-1">240p is safest for low RAM; 360/480p improve visual quality.</p>
						</div>
						<button
							type="submit"
							disabled={submitting || !file}
							className="mt-2 inline-flex items-center justify-center rounded bg-indigo-600 text-white px-4 py-2 disabled:opacity-50"
						>
							{submitting ? "Starting..." : "Translate"}
						</button>
						{error ? <div className="text-sm text-rose-600">{error}</div> : null}
					</div>
				</div>
			</div>

			{job ? (
				<div className="border rounded-lg p-4 bg-white shadow-sm">
					<div className="flex items-center justify-between mb-3">
						<div className="text-sm font-medium">Job: {job.job_id}</div>
						<div className="text-sm text-gray-600 capitalize">{job.status}</div>
					</div>
					<Progress value={job.progress} label={job.message || "Processing"} />
					{job.status === "completed" && resultHref ? (
						<div className="mt-4">
							<a
								href={resultHref}
								className="inline-flex items-center justify-center rounded bg-emerald-600 text-white px-4 py-2"
								download
							>
								Download Result
							</a>
						</div>
					) : null}
					{job.status === "failed" ? (
						<div className="mt-3 text-sm text-rose-600">Processing failed. Check backend logs.</div>
					) : null}
				</div>
			) : null}
		</form>
	);
}


