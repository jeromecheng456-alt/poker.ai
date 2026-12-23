from train_leduc import all_deals, exploitability, train

deals = all_deals()
assert len(deals) == 24
assert abs(sum(chance for _, chance in deals) - 1) < 1e-9

# A player moving at random. 2.3736 is the figure OpenSpiel gives for Leduc,
# so this checks the best response against outside code.
random_player = exploitability({})
assert abs(random_player - 2.3736) < 0.001, random_player

short, longer = train(10), train(200)
assert len(longer) == 288
for spot, probabilities in longer.items():
    assert abs(sum(probabilities) - 1) < 1e-9, spot
assert 0 <= exploitability(longer) < exploitability(short)
assert exploitability(longer) < 0.1

print("all tests pass")
