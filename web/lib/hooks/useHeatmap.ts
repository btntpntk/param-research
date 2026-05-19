import { useQuery } from "@tanstack/react-query";
import { fetchHeatmap } from "@/lib/api/heatmap";

export const useHeatmap = (jobId: string | null) =>
  useQuery({
    queryKey: ["heatmap", jobId],
    queryFn: () => fetchHeatmap(jobId!),
    enabled: !!jobId,
    staleTime: Infinity,
  });
