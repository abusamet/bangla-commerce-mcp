# Tool Recipes — Example Agent Workflows

Copy-paste starting points for agents connected to `bangla-commerce-mcp`.

## Recipe 1: Turn a messy inbox message into an order row

> Customer message: "apu 2 ta lal saree nibo, COD, mirpur 10, 01712345678"
>
> 1. `parse_order_message` → quantity 2, colours ["red"],
>    payment cash_on_delivery, zone inside_dhaka, phone +8801712345678,
>    missing ["name"].
> 2. `missing_order_fields` → ask only the name question, in Banglish.
> 3. After the reply, present the summary for human confirmation.

## Recipe 2: Clean a lead list's phone numbers

> For each row, call `validate_bd_phone`. Keep `normalized` (+880 form)
> as the canonical value, flag `valid: false` rows for manual review, and
> treat `operator_by_prefix` as the original allocation only — ported
> numbers may be on another network now.

## Recipe 3: Split deliveries by zone before booking a courier

> For each confirmed order address, call `delivery_zone`. Group
> `inside_dhaka` and `outside_dhaka` separately; send `unknown` to the
> admin to classify. Apply the shop's own charge table afterwards — the
> tool deliberately returns no charge.

## Recipe 4: Quote amounts the Bangladeshi way

> `format_bdt` with `{"amount": 120000}` → `৳1,20,000` ("1.2 lakh taka").
> With `"bangla_digits": true` → `৳১,২০,০০০` for Bangla-script replies.

## Recipe 5: Daily order digest for the owner

> Parse the day's messages, count complete vs incomplete orders, list the
> most common missing field, and total stated amounts with `format_bdt`.
> Report only what customers actually wrote — do not estimate revenue
> from incomplete orders.
