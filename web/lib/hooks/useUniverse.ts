import { useQuery } from "@tanstack/react-query";
import { getUniverse } from "@/lib/api/universe";

export const useUniverse = () => useQuery({ queryKey: ["universe"], queryFn: getUniverse });
