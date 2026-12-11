from datetime import date
from decimal import Decimal

from pydantic import (
    BaseModel,
    Field,
    model_validator
)


class StockPrice(BaseModel):

    symbol: str

    trading_date: date

    open_price: Decimal = Field(gt=0)

    high_price: Decimal = Field(gt=0)

    low_price: Decimal = Field(gt=0)

    close_price: Decimal = Field(gt=0)

    volume: int = Field(ge=0)

    @model_validator(mode="after")
    def validate_prices(self):

        if self.high_price < max(
            self.open_price,
            self.close_price,
            self.low_price
        ):

            raise ValueError(
                "Invalid high price"
            )

        if self.low_price > min(
            self.open_price,
            self.close_price
        ):

            raise ValueError(
                "Invalid low price"
            )

        return self