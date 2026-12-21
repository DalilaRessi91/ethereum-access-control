// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Jackpot {
    uint256 private count;
    address private winner;
    uint256 private winBlock;

    function play() external payable {
        require(msg.value == 0.1 ether);
        count++;
        if (count % 10 == 0) {
            winner = msg.sender;
            winBlock = block.number;
        }
    }

    function claim() external {
        require(msg.sender == winner && block.number > winBlock);
        winner = address(0);
        payable(msg.sender).transfer(address(this).balance);
    }
}
