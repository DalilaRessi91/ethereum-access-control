// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Recoverable {
    address public owner;
    bytes32 private recoveryCodeHash;

    constructor(bytes32 codeHash) payable {
        owner = msg.sender;
        recoveryCodeHash = codeHash;
    }

    function recover(bytes32 code) external {
        require(keccak256(abi.encodePacked(code)) == recoveryCodeHash);
        owner = msg.sender;
    }

    function withdraw() external {
        require(msg.sender == owner);
        payable(msg.sender).transfer(address(this).balance);
    }
}
