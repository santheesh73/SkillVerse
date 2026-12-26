import PerformanceReport from "@/features/evaluation/performance-report";

export default async function Page({ params }: { params: Promise<{ sessionId: string }> }) {
  return <PerformanceReport sessionId={(await params).sessionId} />;
}
