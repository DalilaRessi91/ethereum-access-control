// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Recoverable {
    address public owner;
    bytes32 private recoveryCode;

    constructor(bytes32 code) payable {
        owner = msg.sender;
        recoveryCode = code;
    }

    function recover(bytes32 code) external {
        require(code == recoveryCode);
        owner = msg.sender;
    }

    function withdraw() external {
        require(msg.sender == owner);
        payable(msg.sender).transfer(address(this).balance);
    }
}
