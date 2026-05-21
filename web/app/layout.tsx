import "./globals.css";

export const metadata = {
	title: "AV2AV Translator",
	description: "Translate speech and lips between languages",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
	return (
		<html lang="en">
			<body>
				{children}
			</body>
		</html>
	);
}


