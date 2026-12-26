import ReplayStudio from "@/features/mistake-replay/replay-studio";

export default async function Page({ params }: { params: Promise<{ attemptId: string }> }) {
  return <ReplayStudio attemptId={(await params).attemptId} />;
}
