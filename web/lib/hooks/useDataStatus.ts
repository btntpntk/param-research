import { useQuery } from "@tanstack/react-query";
import { getDataStatus } from "@/lib/api/universe";

export const useDataStatus = () =>
  useQuery({ queryKey: ["data-status"], queryFn: getDataStatus, refetchInterval: 30_000 });
