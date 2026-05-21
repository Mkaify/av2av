/* eslint-disable react-hooks/exhaustive-deps */
"use client";
import { useEffect, useRef, useState } from "react";

type Props = {
	onRecorded: (file: File) => void;
	disabled?: boolean;
};

export default function Recorder({ onRecorded, disabled }: Props) {
	const videoRef = useRef<HTMLVideoElement | null>(null);
	const mediaStreamRef = useRef<MediaStream | null>(null);
	const recorderRef = useRef<MediaRecorder | null>(null);
	const chunksRef = useRef<Blob[]>([]);
	const [recording, setRecording] = useState(false);
	const [ready, setReady] = useState(false);

	useEffect(() => {
		let mounted = true;
		(async () => {
			try {
				const stream = await navigator.mediaDevices.getUserMedia({
					video: { width: { ideal: 1280 }, height: { ideal: 720 } },
					audio: true,
				});
				if (!mounted) return;
				mediaStreamRef.current = stream;
				if (videoRef.current) {
					videoRef.current.srcObject = stream;
					await videoRef.current.play().catch(() => {});
				}
				setReady(true);
			} catch {
				setReady(false);
			}
		})();
		return () => {
			mounted = false;
			if (mediaStreamRef.current) {
				mediaStreamRef.current.getTracks().forEach((t) => t.stop());
			}
		};
	}, []);

	const start = () => {
		if (!mediaStreamRef.current) return;
		const mime = MediaRecorder.isTypeSupported("video/webm;codecs=vp9")
			? "video/webm;codecs=vp9"
			: "video/webm;codecs=vp8";
		const rec = new MediaRecorder(mediaStreamRef.current, { mimeType: mime, videoBitsPerSecond: 2_000_000 });
		chunksRef.current = [];
		rec.ondataavailable = (e) => {
			if (e.data && e.data.size > 0) chunksRef.current.push(e.data);
		};
		rec.onstop = async () => {
			const blob = new Blob(chunksRef.current, { type: mime });
			// Some backends prefer mp4; we will still upload webm and let backend handle re-encode via ffmpeg resize step
			const file = new File([blob], "recorded.webm", { type: blob.type });
			onRecorded(file);
		};
		rec.start();
		recorderRef.current = rec;
		setRecording(true);
	};

	const stop = () => {
		recorderRef.current?.stop();
		setRecording(false);
	};

	return (
		<div className="border rounded-lg p-4 bg-white shadow-sm">
			<div className="aspect-video bg-black/5 rounded mb-3 overflow-hidden">
				<video ref={videoRef} className="w-full h-full object-cover" muted playsInline />
			</div>
			<div className="flex gap-2">
				<button
					type="button"
					onClick={start}
					disabled={!ready || recording || disabled}
					className="px-4 py-2 rounded bg-emerald-600 text-white disabled:opacity-50"
				>
					Start
				</button>
				<button
					type="button"
					onClick={stop}
					disabled={!recording || disabled}
					className="px-4 py-2 rounded bg-rose-600 text-white disabled:opacity-50"
				>
					Stop
				</button>
			</div>
		</div>
	);
}


