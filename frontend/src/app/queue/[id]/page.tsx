import { notFound } from "next/navigation";
import { getReviewRecord } from "@/lib/api";
import { ReviewDetailWorkspace } from "./review-detail-workspace";

export default async function QueueDetailPage({ params }: { params: { id: string } }) {
  const ticket = await getReviewRecord(params.id).catch(() => null);
  if (!ticket) {
    notFound();
  }

  return <ReviewDetailWorkspace initialTicket={ticket} />;
}
