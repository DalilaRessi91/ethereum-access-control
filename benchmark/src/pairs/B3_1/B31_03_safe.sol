// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Jackpot {
    uint256 private count;

    function play() external payable {
        require(msg.value == 0.1 ether);
        count++;
        if (count % 10 == 0) {
            payable(msg.sender).transfer(address(this).balance);
        }
    }
}
