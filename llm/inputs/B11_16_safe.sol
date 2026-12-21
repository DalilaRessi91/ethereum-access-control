// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Treasury {
    address public owner;

    constructor() payable {
        owner = msg.sender;
    }

    receive() external payable {}

    function withdraw(address payable to, uint256 amount) external {
        require(msg.sender == owner);
        _withdraw(to, amount);
    }

    function withdrawAll(address payable to) external {
        require(msg.sender == owner);
        _withdraw(to, address(this).balance);
    }

    function _withdraw(address payable to, uint256 amount) internal {
        to.transfer(amount);
    }
}
