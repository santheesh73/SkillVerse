import { Atlas } from "@/features/skills/atlas";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <Atlas id={id} />;
}
