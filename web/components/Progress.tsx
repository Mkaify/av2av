type Props = {
	value: number;
	label?: string;
};

export default function Progress({ value, label }: Props) {
	return (
		<div className="w-full">
			<div className="flex items-center justify-between mb-2">
				<span className="text-sm text-gray-600">{label || "Progress"}</span>
				<span className="text-sm font-medium text-gray-900">{value}%</span>
			</div>
			<div className="w-full h-3 bg-gray-200 rounded">
				<div
					className="h-3 bg-indigo-600 rounded transition-all"
					style={{ width: `${Math.min(100, Math.max(0, value))}%` }}
				/>
			</div>
		</div>
	);
}


