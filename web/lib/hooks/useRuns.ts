import { useQuery } from "@tanstack/react-query";
import { getRun, listRuns } from "@/lib/api/runs";

export const useRuns = () => useQuery({ queryKey: ["runs"], queryFn: listRuns });
export const useRun = (id: string) =>
  useQuery({ queryKey: ["run", id], queryFn: () => getRun(id), enabled: !!id });
