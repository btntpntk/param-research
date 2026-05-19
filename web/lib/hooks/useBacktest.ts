import { useMutation } from "@tanstack/react-query";
import { runBacktest } from "@/lib/api/backtest";

export const useBacktest = () => useMutation({ mutationFn: runBacktest });
