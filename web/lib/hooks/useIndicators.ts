import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { deleteIndicator, listIndicators, putIndicator } from "@/lib/api/indicators";

export const useIndicators = () => useQuery({ queryKey: ["indicators"], queryFn: listIndicators });

export function usePutIndicator() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ name, source }: { name: string; source: string }) => putIndicator(name, source),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["indicators"] }),
  });
}

export function useDeleteIndicator() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: deleteIndicator,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["indicators"] }),
  });
}
