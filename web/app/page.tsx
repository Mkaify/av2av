import UploadForm from "@/components/UploadForm";

export default function Page() {
	return (
		<main className="min-h-screen">
			<div className="max-w-5xl mx-auto px-4 py-10">
				<header className="mb-8">
					<h1 className="text-2xl md:text-3xl font-semibold">AV2AV Translator</h1>
					<p className="text-gray-600 mt-2">
						Upload or record a short video, choose source and target languages, and get a translated, lip-synced result.
					</p>
				</header>
				<UploadForm />
			</div>
		</main>
	);
}


