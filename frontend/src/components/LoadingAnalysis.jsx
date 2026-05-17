import { motion } from "framer-motion";
import { Activity, Brain, Newspaper, Sigma } from "lucide-react";

const steps = [
  { label: "Fetching prices", icon: Activity },
  { label: "Computing indicators", icon: Sigma },
  { label: "Reading news", icon: Newspaper },
  { label: "Generating thesis", icon: Brain }
];

export function LoadingAnalysis() {
  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      {steps.map((step, index) => {
        const Icon = step.icon;
        return (
          <motion.div
            key={step.label}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.08 }}
            className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="flex items-center gap-3">
              <div className="grid h-10 w-10 place-items-center rounded-md bg-slate-100 text-cobalt dark:bg-slate-800">
                <Icon size={20} />
              </div>
              <div>
                <p className="text-sm font-semibold">{step.label}</p>
                <div className="mt-2 h-1.5 w-28 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                  <motion.div
                    className="h-full rounded-full bg-teal"
                    animate={{ x: ["-100%", "120%"] }}
                    transition={{ duration: 1.1, repeat: Infinity, ease: "easeInOut", delay: index * 0.1 }}
                    style={{ width: "70%" }}
                  />
                </div>
              </div>
            </div>
          </motion.div>
        );
      })}
    </div>
  );
}

