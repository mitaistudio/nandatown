# Message Drop Experiment — Marketplace

I ran the marketplace scenario as my baseline: 50 buyers, 50 sellers, 
seed 42, 10,000 ticks. Every message got through, 53.2% of pairs 
struck a deal, and 467 unique buyer-seller conversations happened. 

Then I changed one thing. I set failures.message_drop to 0.05, 
dropping 5% of messages at random, and reran the same scenario.

I expected the deal rate to fall. The logic felt obvious: if buyers 
and sellers can't reliably hear each other, some negotiations just 
die mid-conversation. An offer goes out, no one receives it, no deal. 
I also expected delivery rate to land around 95%.

Delivery rate did fall, to 94.1%. But deal rate went up, from 53.2% 
to 57.2%. 

| Metric          | Baseline | 5% drop |
|-----------------|----------|---------|
| Delivery rate   | 100%     | 94.1%   |
| Deal rate       | 53.2%    | 57.2%   |
| Total messages  | 2000     | 1151    |
| Unique pairs    | 467      | 286     |
| Rejection rate  | 46.8%    | 37.8%   |

The market got quieter. Only 286 unique pairs negotiated, compared 
to 467 in the baseline. But the pairs that did connect closed deals 
at a higher rate, and rejection rate fell from 46.8% to 37.8%.

My read: message drop acts as an accidental filter. When an early 
message gets lost, that pairing never gets going and both agents 
move on. The conversations that do happen are between agents who 
successfully exchanged at least one message, which skews the pool 
toward better matches. The market shrinks but the deals that happen 
are cleaner.

What this tells me is that noise and efficiency aren't always in 
opposition. A little unreliability pruned the low-quality negotiations 
before they wasted anyone's time. The tension worth exploring next: 
at what drop rate does this flip, and the market starts losing good 
deals too?

Tools: Claude (claude.ai) for setup guidance and writing, nest-core 
CLI for running scenarios and generating trace reports.