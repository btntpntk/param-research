import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { deleteStrategy, getStrategy, listStrategies, putStrategy } from "@/lib/api/strategies";
import type { Strategy } from "@/lib/api/types";

export const useStrategies = () => useQuery({ queryKey: ["strategies"], queryFn: listStrategies });

export const useStrategy = (id: string) =>
  useQuery({ queryKey: ["strategy", id], queryFn: () => getStrategy(id), enabled: !!id });

export function usePutStrategy() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, body }: { id: string; body: Strategy }) => putStrategy(id, body),
    onSuccess: (_d, vars) => {
      qc.invalidateQueries({ queryKey: ["strategies"] });
      qc.invalidateQueries({ queryKey: ["strategy", vars.id] });
    },
  });
}

export function useDeleteStrategy() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: deleteStrategy,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["strategies"] }),
  });
}
