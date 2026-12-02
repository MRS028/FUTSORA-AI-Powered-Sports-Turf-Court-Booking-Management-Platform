# DEMO: Advance Payment (অগ্রিম পেমেন্ট)

> DEMO document written for the FUTSORA project. The percentage is a demo value; each real venue sets its own.
> এটি FUTSORA প্রজেক্টের জন্য লেখা ডেমো নথি। শতকরা হার ডেমো মান; আসল ভেন্যু নিজের হার ঠিক করে।

## How much to pay (কত দিতে হবে)

To confirm a booking, the player pays an advance. In the demo setting the advance is 30% of the total price. The rest is paid at the venue. The exact advance for a booking is shown in the price quote.

booking নিশ্চিত করতে advance দিতে হয়। demo সেটিংয়ে advance মোট দামের ৩০%। বাকি টাকা ভেন্যুতে দিতে হয়। প্রতিটি booking-এর advance দাম দেখার সময় জানানো হয়।

## Payment methods (পেমেন্ট পদ্ধতি)

Online payment goes through SSLCommerz, which supports cards and mobile banking. The website never sees or stores card numbers. A booking is confirmed only after the server verifies the payment with the gateway. Reaching the success page alone does not confirm it.

অনলাইন পেমেন্ট SSLCommerz দিয়ে হয়, কার্ড ও মোবাইল ব্যাংকিং চলে। আমরা কার্ডের নম্বর দেখি বা রাখি না। gateway-র কাছে যাচাই হলেই কেবল booking confirmed হয়; শুধু success পেজে পৌঁছালে হয় না।

## Paid twice (দুইবার পেমেন্ট)

If the same booking is paid twice by mistake, the extra amount is refunded.

ভুলে একই booking-এ দুইবার পেমেন্ট হলে অতিরিক্ত টাকা ফেরত দেওয়া হয়।
