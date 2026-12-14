import { Link } from "react-router-dom";
import { Compass } from "lucide-react";
import { EmptyState } from "../components/ui";

export default function NotFoundPage() {
  return (
    <div className="shell py-16">
      <EmptyState
        icon={<Compass size={20} />}
        title="This route has no sample"
        description="The page you requested is not part of the FabricSpec workspace."
        actionLabel="Return to dashboard"
        actionTo="/"
      />
    </div>
  );
}
