import Studio from "@/features/simulations/studio";

export default async function Page({ params, searchParams }: {
  params: Promise<{ sessionId: string }>;
  searchParams: Promise<{ turn?: string | string[] }>;
}) {
  const { sessionId } = await params;
  const { turn } = await searchParams;
  return <Studio sessionId={sessionId} focusTurn={typeof turn === "string" ? turn : undefined} />;
}
