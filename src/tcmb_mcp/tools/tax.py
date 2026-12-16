"""KDV ve stopaj araçları."""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from .. import tax
from ._common import user_errors


def register(mcp: MCPServer) -> None:
    @mcp.tool()
    @user_errors
    def calculate_vat(amount: str, rate: str = "20", includes_vat: bool = False) -> dict:
        """KDV hesaplar. includes_vat=True ise tutar KDV dahildir ve KDV içinden ayrılır.

        Geçerli oranlar: 1, 10, 20.
        """
        return tax.calculate_vat(amount, rate, includes_vat=includes_vat).to_dict()

    @mcp.tool()
    @user_errors
    def calculate_vat_withholding(net_amount: str, rate: str = "20", ratio: str = "5/10") -> dict:
        """KDV tevkifatı hesaplar (ör. 5/10, 9/10). Satıcıya ödenecek tutarı da verir."""
        return tax.calculate_vat_withholding(net_amount, rate, ratio).to_dict()

    @mcp.tool()
    @user_errors
    def calculate_withholding(
        amount: str,
        income_type: str = "serbest_meslek",
        rate: str | None = None,
        amount_is_net: bool = False,
        vat_rate: str | None = None,
    ) -> dict:
        """Gelir vergisi stopajı hesaplar (serbest meslek makbuzu, kira, telif).

        Args:
            amount: Brüt tutar; amount_is_net=True ise ele geçecek net tutar.
            income_type: serbest_meslek, kira ya da telif.
            rate: Özel stopaj oranı (%); verilirse income_type oranını ezer.
            vat_rate: Verilirse brüt üzerinden KDV hesaplanır (ör. serbest meslek için 20).
        """
        return tax.calculate_withholding(
            amount, income_type=income_type, rate=rate, amount_is_net=amount_is_net, vat_rate=vat_rate
        ).to_dict()

    @mcp.tool()
    @user_errors
    def list_tax_rates() -> dict:
        """Sunucunun bildiği KDV, tevkifat ve stopaj oranlarını listeler."""
        return {
            "vat_rates": [str(r) for r in tax.VAT_RATES],
            "vat_withholding_ratios": list(tax.VAT_WITHHOLDING_RATIOS),
            "withholding_rates": {k: str(v) for k, v in tax.WITHHOLDING_RATES.items()},
            "note": "Oranlar mevzuatla değişebilir; resmi kaynaktan doğrulayın.",
        }
