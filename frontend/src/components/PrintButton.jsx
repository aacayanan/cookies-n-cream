import { Printer } from "lucide-react";
import { Button } from "@/components/ui/button";

function PrintButton() {
  return (
    <Button
      type="button"
      variant="outline"
      onClick={() => window.print()}
      data-print-hide
    >
      <Printer aria-hidden="true" />
      Print / Preview
    </Button>
  );
}

export default PrintButton;